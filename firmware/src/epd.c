/*
 * SSD1681 1.54" 200 x 200 panel (GDEY0154D67 class) behind a switched rail.
 *
 * The rail goes off after every refresh, so the controller forgets its RAM. A partial refresh compares the new
 * picture (RAM 0x24) with the old one (RAM 0x26), so the driver keeps the last picture and writes both.
 *
 * Command values follow the SSD1681 datasheet and Good Display's GDEY0154D67 example (waveforms from the panel's
 * OTP). Not yet run on a panel: timings are checked at bring-up.
 */
#include <string.h>

#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/spi.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "hw.h"
#include "render.h"

LOG_MODULE_REGISTER(epd, LOG_LEVEL_INF);

#define NODE DT_NODELABEL(epd)

#define CMD_DRIVER_OUTPUT  0x01
#define CMD_DEEP_SLEEP     0x10
#define CMD_ENTRY_MODE     0x11
#define CMD_SW_RESET       0x12
#define CMD_TEMP_SENSOR    0x18
#define CMD_ACTIVATE       0x20
#define CMD_UPDATE_CTRL2   0x22
#define CMD_RAM_NEW        0x24
#define CMD_RAM_OLD        0x26
#define CMD_BORDER         0x3C
#define CMD_RAM_X          0x44
#define CMD_RAM_Y          0x45
#define CMD_RAM_X_COUNTER  0x4E
#define CMD_RAM_Y_COUNTER  0x4F

/* Clock and analog on, load temperature and waveform, display, everything off again */
#define UPDATE_FULL        0xF7
#define UPDATE_PARTIAL     0xFF

#define RAIL_ON_MS         10 /* guess: 4.7 uF behind Q1 */
#define RESET_MS           10
#define BUSY_RESET_MS      200
#define BUSY_FULL_MS       6000 /* about 2 s at room temperature, longer when cold */
#define BUSY_PARTIAL_MS    2000 /* about 0.3 to 0.5 s */

static const struct spi_dt_spec spi = SPI_DT_SPEC_GET(NODE, SPI_OP_MODE_MASTER | SPI_TRANSFER_MSB | SPI_WORD_SET(8));
static const struct gpio_dt_spec cs = GPIO_DT_SPEC_GET(NODE, select_gpios);
static const struct gpio_dt_spec dc = GPIO_DT_SPEC_GET(NODE, dc_gpios);
static const struct gpio_dt_spec rst = GPIO_DT_SPEC_GET(NODE, reset_gpios);
static const struct gpio_dt_spec busy = GPIO_DT_SPEC_GET(NODE, busy_gpios);
static const struct gpio_dt_spec power = GPIO_DT_SPEC_GET_OR(NODE, power_gpios, {0});

static uint8_t shown[LCD_BYTES];
static bool shown_valid; /* `shown` is what the panel displays */
static bool awake;       /* rail on and controller set up */
static struct epd_timing timing;

static int rail(bool on)
{
	return power.port ? gpio_pin_set_dt(&power, on) : 0;
}

/* Every line to the panel low, then the rail off. The order matters: a high line would feed the panel. */
static void lines_low(void)
{
	gpio_pin_configure(cs.port, cs.pin, GPIO_OUTPUT_LOW);
	gpio_pin_configure(dc.port, dc.pin, GPIO_OUTPUT_LOW);
	if (power.port) {
		gpio_pin_configure(rst.port, rst.pin, GPIO_OUTPUT_LOW);
	} else { /* the panel stays powered: leave it out of reset, in deep sleep */
		gpio_pin_configure_dt(&rst, GPIO_OUTPUT_INACTIVE);
		gpio_pin_configure_dt(&cs, GPIO_OUTPUT_INACTIVE);
	}
	gpio_pin_configure(busy.port, busy.pin, GPIO_DISCONNECTED); /* it floats while the panel is off */
}

int epd_power(bool on)
{
	int err;

	if (!on) {
		lines_low();
		awake = false;
		return rail(false);
	}
	err = rail(true);
	k_msleep(RAIL_ON_MS);
	err = err ? err : gpio_pin_configure_dt(&cs, GPIO_OUTPUT_INACTIVE);
	err = err ? err : gpio_pin_configure_dt(&dc, GPIO_OUTPUT_INACTIVE);
	err = err ? err : gpio_pin_configure_dt(&rst, GPIO_OUTPUT_INACTIVE);
	err = err ? err : gpio_pin_configure_dt(&busy, GPIO_INPUT);
	return err;
}

int epd_busy(void)
{
	return gpio_pin_get_dt(&busy);
}

/* BUSY is on P2, which has no interrupts, so poll it */
static int wait_idle(int timeout_ms)
{
	int64_t end = k_uptime_get() + timeout_ms;

	while (gpio_pin_get_dt(&busy) == 1) {
		if (k_uptime_get() > end) {
			LOG_ERR("BUSY stuck high for %d ms", timeout_ms);
			return -ETIMEDOUT;
		}
		k_msleep(2);
	}
	return 0;
}

static int send(const uint8_t *data, size_t len)
{
	const struct spi_buf buf = {.buf = (void *)data, .len = len};
	const struct spi_buf_set set = {.buffers = &buf, .count = 1};

	return spi_write_dt(&spi, &set);
}

static int command(uint8_t cmd, const uint8_t *data, size_t len)
{
	uint8_t c = cmd; /* the SPI DMA reads RAM only */
	int err;

	gpio_pin_set_dt(&cs, 1);
	gpio_pin_set_dt(&dc, 0);
	err = send(&c, 1);
	gpio_pin_set_dt(&dc, 1);
	if (!err && len) {
		err = send(data, len);
	}
	gpio_pin_set_dt(&cs, 0);
	return err;
}

#define COMMAND(cmd, ...)                                                                                      \
	({                                                                                                     \
		uint8_t d_[] = {__VA_ARGS__};                                                                  \
		command(cmd, d_, sizeof(d_));                                                                  \
	})

static int wake(void)
{
	int err = epd_power(true);

	if (err) {
		return err;
	}
	gpio_pin_set_dt(&rst, 1);
	k_msleep(RESET_MS);
	gpio_pin_set_dt(&rst, 0);
	k_msleep(RESET_MS);
	err = wait_idle(BUSY_RESET_MS);
	err = err ? err : command(CMD_SW_RESET, NULL, 0);
	k_msleep(RESET_MS);
	err = err ? err : wait_idle(BUSY_RESET_MS);
	err = err ? err : COMMAND(CMD_DRIVER_OUTPUT, LCD_H - 1, 0, 0);
	err = err ? err : COMMAND(CMD_ENTRY_MODE, 0x03); /* x then y, both counting up */
	err = err ? err : COMMAND(CMD_RAM_X, 0, LCD_STRIDE - 1);
	err = err ? err : COMMAND(CMD_RAM_Y, 0, 0, LCD_H - 1, 0);
	err = err ? err : COMMAND(CMD_TEMP_SENSOR, 0x80); /* the panel's own */
	awake = err == 0;
	return err;
}

static int write_ram(uint8_t cmd, const uint8_t *data)
{
	int err = COMMAND(CMD_RAM_X_COUNTER, 0);

	err = err ? err : COMMAND(CMD_RAM_Y_COUNTER, 0, 0);
	return err ? err : command(cmd, data, LCD_BYTES);
}

int epd_init(void)
{
	if (!spi_is_ready_dt(&spi) || !gpio_is_ready_dt(&cs) || !gpio_is_ready_dt(&busy)) {
		return -ENODEV;
	}
	if (power.port) {
		int err = gpio_pin_configure_dt(&power, GPIO_OUTPUT_INACTIVE);

		if (err) {
			return err;
		}
	}
	lines_low();
	return 0;
}

int epd_show(const uint8_t *panel, enum epd_mode mode, bool keep_on)
{
	int64_t t = k_uptime_get();
	int err = 0;

	if (!shown_valid) {
		mode = EPD_FULL;
	}
	if (!awake) {
		err = wake();
	}
	timing.init_ms = k_uptime_delta(&t);

	/* 0x05: the border follows the full waveform. 0x80: leave it alone. */
	err = err ? err : COMMAND(CMD_BORDER, mode == EPD_FULL ? 0x05 : 0x80);
	err = err ? err : write_ram(CMD_RAM_OLD, mode == EPD_FULL ? panel : shown);
	err = err ? err : write_ram(CMD_RAM_NEW, panel);
	err = err ? err : COMMAND(CMD_UPDATE_CTRL2, mode == EPD_FULL ? UPDATE_FULL : UPDATE_PARTIAL);
	err = err ? err : command(CMD_ACTIVATE, NULL, 0);
	timing.write_ms = k_uptime_delta(&t);
	if (!err) {
		k_msleep(1); /* BUSY rises a moment after the command */
		err = wait_idle(mode == EPD_FULL ? BUSY_FULL_MS : BUSY_PARTIAL_MS);
	}
	timing.refresh_ms = k_uptime_delta(&t);

	if (err) {
		LOG_ERR("refresh failed (%d)", err);
		shown_valid = false;
	} else {
		memcpy(shown, panel, sizeof(shown));
		shown_valid = true;
	}
	if (err || !keep_on) {
		epd_off();
	}
	return err;
}

void epd_off(void)
{
	if (awake) {
		COMMAND(CMD_DEEP_SLEEP, 0x01);
	}
	epd_power(false);
}

void epd_forget(void)
{
	shown_valid = false;
}

void epd_timing_get(struct epd_timing *t)
{
	*t = timing;
}
