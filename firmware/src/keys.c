#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>

#include "hw.h"

#define DEBOUNCE_MS 20

/* Index = enum sct_edge */
static const struct gpio_dt_spec keys[4] = {
	GPIO_DT_SPEC_GET(DT_ALIAS(btn_n), gpios),
	GPIO_DT_SPEC_GET(DT_ALIAS(btn_e), gpios),
	GPIO_DT_SPEC_GET(DT_ALIAS(btn_s), gpios),
	GPIO_DT_SPEC_GET(DT_ALIAS(btn_w), gpios),
};
static struct gpio_callback callbacks[4];
static void (*changed_cb)(uint8_t pressed, int64_t at);
static atomic_t state;

static uint8_t read_all(void)
{
	uint8_t s = 0;

	for (int i = 0; i < 4; i++) {
		s |= gpio_pin_get_dt(&keys[i]) == 1 ? BIT(i) : 0;
	}
	return s;
}

static void settled(struct k_work *work)
{
	ARG_UNUSED(work);

	uint8_t now = read_all();

	if (atomic_set(&state, now) != now) {
		changed_cb(now, k_uptime_get());
	}
}
static K_WORK_DELAYABLE_DEFINE(settle_work, settled);

static void on_edge(const struct device *port, struct gpio_callback *cb, uint32_t pins)
{
	ARG_UNUSED(port);
	ARG_UNUSED(cb);
	ARG_UNUSED(pins);
	k_work_reschedule(&settle_work, K_MSEC(DEBOUNCE_MS));
}

int keys_init(void (*changed)(uint8_t pressed, int64_t at))
{
	changed_cb = changed;
	for (int i = 0; i < 4; i++) {
		int err = gpio_is_ready_dt(&keys[i]) ? 0 : -ENODEV;

		err = err ? err : gpio_pin_configure_dt(&keys[i], GPIO_INPUT);
		gpio_init_callback(&callbacks[i], on_edge, BIT(keys[i].pin));
		err = err ? err : gpio_add_callback(keys[i].port, &callbacks[i]);
		err = err ? err : gpio_pin_interrupt_configure_dt(&keys[i], GPIO_INT_EDGE_BOTH);
		if (err) {
			return err;
		}
	}
	atomic_set(&state, read_all());
	return 0;
}

uint8_t keys_pressed(void)
{
	return atomic_get(&state);
}

int keys_arm_wakeup(void)
{
	for (int i = 0; i < 4; i++) {
		int err = gpio_pin_configure_dt(&keys[i], GPIO_INPUT);

		err = err ? err : gpio_pin_interrupt_configure_dt(&keys[i], GPIO_INT_LEVEL_ACTIVE);
		if (err) {
			return err;
		}
	}
	return 0;
}
