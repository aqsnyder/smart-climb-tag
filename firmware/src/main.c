/*
 * The tag. One loop owns the screen and the buttons; BLE writes land in ble.c and wake it through app_effect().
 * It sleeps until the next event or deadline.
 */
#include <string.h>

#include <app_version.h>
#include <zephyr/device.h>
#include <zephyr/dfu/mcuboot.h>
#include <zephyr/drivers/hwinfo.h>
#include <zephyr/drivers/watchdog.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/poweroff.h>

#include "app.h"
#include "render.h"

LOG_MODULE_REGISTER(app, LOG_LEVEL_INF);

#define MINUTE_MS         (60 * 1000)
#define DAY_MS            (24LL * 60 * MINUTE_MS)
#define MAX_SLEEP_MS      (5 * MINUTE_MS) /* also how often the watchdog is fed */
#define WATCHDOG_MS       (12 * MINUTE_MS)
#define VOTE_SAVE_MS      (5 * MINUTE_MS) /* docs/ble-protocol.md, Vote handling */
#define BATTERY_EVERY_MS  (60 * MINUTE_MS)
#define SETTLE_MS         1000 /* still for this long before the screen turns (guess) */
#define LEVEL_SAMPLE_MS   100
#define LEVEL_DRAW_EVERY  5 /* samples */
#define DFU_WINDOW_MS     (10 * MINUTE_MS)
#define WAKE_HOLD_MS      2000
#define TILT_ALERT_TENTHS 50

#define EV_KEYS   BIT(0)
#define EV_MOVED  BIT(1)
#define EV_EFFECT BIT(2)
#define EV_REDRAW BIT(3)
#define EV_PRESS  BIT(4)
#define EV_ALL    (EV_KEYS | EV_MOVED | EV_EFFECT | EV_REDRAW | EV_PRESS)

struct app app;
static K_MUTEX_DEFINE(lock);
static K_EVENT_DEFINE(events);

static struct buttons buttons;
static uint32_t effects; /* SCT_FX_... not handled yet, under the lock */
static enum btn_event injected;
static K_MUTEX_DEFINE(screen_lock);
static bool screen_held;
static uint8_t fb[LCD_BYTES], panel[LCD_BYTES];
static uint16_t partials;
static int64_t last_full;

/* Deadlines of the loop, INT64_MAX = none */
static int64_t settle_at = INT64_MAX, save_votes_at = INT64_MAX, battery_at, level_at = INT64_MAX;
static int32_t level_x, level_y; /* low-passed, mg x 16 */
static int level_n;

void app_lock(void)
{
	k_mutex_lock(&lock, K_FOREVER);
}

void app_unlock(void)
{
	k_mutex_unlock(&lock);
}

void app_redraw(void)
{
	k_event_post(&events, EV_REDRAW);
}

void app_hold_screen(bool hold)
{
	k_mutex_lock(&screen_lock, K_FOREVER); /* waits for a refresh that is running */
	screen_held = hold;
	k_mutex_unlock(&screen_lock);
	if (!hold) {
		epd_forget();
		app_redraw();
	}
}

void app_press(enum btn_event ev)
{
	injected = ev;
	k_event_post(&events, EV_PRESS);
}

/* Presses queue up: a refresh takes half a second, and people press faster than that */
struct key_change {
	int64_t at;
	uint8_t pressed;
};
K_MSGQ_DEFINE(key_queue, sizeof(struct key_change), 32, 8);

static void on_keys(uint8_t pressed, int64_t at)
{
	const struct key_change k = {.at = at, .pressed = pressed};

	k_msgq_put(&key_queue, &k, K_NO_WAIT);
	k_event_post(&events, EV_KEYS);
}

static void on_moved(void)
{
	k_event_post(&events, EV_MOVED);
}

void app_effect(const struct sct_effect *fx)
{
	app_lock();
	effects |= fx->fx;
	if (fx->fx & SCT_FX_TIME) {
		app.clock_offset_ms = (fx->unix_utc + fx->tz_offset_min * 60LL) * 1000 - k_uptime_get();
		app.time_known = true;
	}
	if (fx->fx & SCT_FX_DFU) {
		app.dfu_until = k_uptime_get() + DFU_WINDOW_MS;
	}
	app_unlock();
	k_event_post(&events, EV_EFFECT);
}

bool app_dfu_open(void)
{
	bool open;

	app_lock();
	open = IS_ENABLED(CONFIG_SCT_DFU_ALWAYS_OPEN) || app.dfu_until > k_uptime_get();
	app_unlock();
	return open;
}

uint8_t app_flags(void)
{
	bool tilted = app.tilt != SCT_TILT_NONE &&
		      (app.tilt > TILT_ALERT_TENTHS || app.tilt < -TILT_ALERT_TENTHS);
	uint8_t extra = (app.tag.qr_active ? SCT_FLAG_PAIRING : 0) |
			(app.battery <= BATTERY_LOW_PERCENT ? SCT_FLAG_LOW_BATT : 0) |
			(tilted ? SCT_FLAG_TILTED : 0) | (app.dfu_until > k_uptime_get() ? SCT_FLAG_DFU : 0);

	return sct_flags(&app.tag, extra);
}

void app_info(struct sct_info_wire *w)
{
	*w = (struct sct_info_wire){
		.version = SCT_PROTO_VERSION,
		.fw = {APP_VERSION_MAJOR, APP_VERSION_MINOR, APP_PATCHLEVEL},
		.tag_id = app.tag.id,
		.state = ui_state(&app.ui),
		.battery = app.battery,
		.battery_mv = app.battery_mv,
		.tilt = app.tilt,
		.rotation = app.rotation,
		.flags = app_flags(),
		.uptime_s = k_uptime_seconds(),
	};
}

/* ---------------------------------------------------------------- screen */
static void draw(enum epd_mode mode, bool invert)
{
	struct render_view v;
	bool keep_on;

	k_mutex_lock(&screen_lock, K_FOREVER);
	if (screen_held) {
		k_mutex_unlock(&screen_lock);
		return;
	}
	app_lock();
	v = (struct render_view){.battery = app.battery, .low_battery = app.battery <= BATTERY_LOW_PERCENT,
				 .tilt = app.tilt, .now = k_uptime_get()};
	render_screen(fb, &app.ui, &v);
	render_to_panel(fb, panel, app.rotation, app.cal.panel_quarter, app.cal.panel_mirror);
	/* More refreshes will follow soon on these screens */
	keep_on = app.ui.screen == UI_VOTING || app.ui.screen == UI_LEVEL;
	app_unlock();

	if (invert) {
		for (size_t i = 0; i < sizeof(panel); i++) {
			panel[i] = ~panel[i];
		}
	}
	/* Clear the ghosting when nobody is waiting for the screen */
	if (!keep_on && !invert &&
	    (partials >= CONFIG_SCT_FULL_REFRESH_EVERY || k_uptime_get() - last_full >= DAY_MS)) {
		mode = EPD_FULL;
	}
	if (epd_show(panel, mode, keep_on) == 0) {
		if (mode == EPD_FULL) {
			partials = 0;
			last_full = k_uptime_get();
		} else {
			partials++;
		}
	}
	k_mutex_unlock(&screen_lock);
}

/* ---------------------------------------------------------------- sensors */
static int read_front(int *x, int *y)
{
	int ax, ay, az, err = accel_read(&ax, &ay, &az);

	if (!err) {
		orient_map(&app.cal.mount, ax, ay, x, y);
	}
	return err;
}

static int16_t offset_tilt(int x, int y)
{
	int16_t t = orient_tilt(x, y);

	return t == SCT_TILT_NONE ? t : t - app.cal.tilt_offset;
}

/* The tag has come to rest. True if the screen must turn. */
static bool settle(void)
{
	int x, y;
	bool turned;

	if (read_front(&x, &y) != 0) {
		return false;
	}
	app_lock();
	uint8_t r = orient_rotation(x, y, app.rotation);

	turned = r != app.rotation;
	app.rotation = r;
	app.tilt = offset_tilt(x, y);
	app_unlock();
	return turned;
}

static void read_battery(void)
{
	int mv = battery_read_mv();

	if (mv < 0) {
		LOG_ERR("battery reading failed (%d)", mv);
		return;
	}
	app_lock();
	app.battery_mv = mv;
	app.battery = battery_percent(mv);
	app_unlock();
}

/* ---------------------------------------------------------------- actions */
static void save_votes(void)
{
	save_votes_at = INT64_MAX;
	app_lock();
	store_save(&app.tag, SCT_FX_SAVE_VOTES);
	app_unlock();
}

static FUNC_NORETURN void power_down(void)
{
	accel_off();
	epd_off();
	hwinfo_clear_reset_cause();
	/* A dome still held would wake the tag at once */
	while (keys_pressed()) {
		k_msleep(50);
	}
	k_msleep(50);
	keys_arm_wakeup();
	sys_poweroff();
}

static FUNC_NORETURN void ship(void)
{
	LOG_INF("ship mode");
	save_votes();
	app_lock();
	app.ui.screen = UI_OFF;
	app_unlock();
	ble_stop();
	draw(EPD_FULL, false);
	power_down();
}

/* True if the screen changed */
static bool act(uint32_t a)
{
	int64_t now = k_uptime_get();

	if (a & UI_ACT_NEW_QR) {
		app_lock();
		if (crypto_random(app.tag.qr_secret, sizeof(app.tag.qr_secret)) != 0) {
			app.tag.qr_active = false; /* never show a guessable secret */
			ui_init(&app.ui, &app.tag, now);
		}
		app_unlock();
	}
	if (a & UI_ACT_SAVE_VOTES) {
		save_votes_at = MIN(save_votes_at, now + VOTE_SAVE_MS);
	}
	if (a & UI_ACT_LEVEL_START) {
		accel_fast(true);
		level_n = 0;
		level_at = now + LEVEL_SAMPLE_MS;
	}
	if (a & UI_ACT_LEVEL_STOP) {
		accel_fast(false);
		level_at = INT64_MAX;
		settle_at = now + SETTLE_MS;
	}
	if (a & (UI_ACT_RESET_ARM | UI_ACT_RESET_DISARM)) {
		store_arm_reset(a & UI_ACT_RESET_ARM);
	}
	if (a & UI_ACT_SHIP) {
		ship();
	}
	return a & UI_ACT_DRAW;
}

static bool button_event(enum btn_event ev, int64_t now)
{
	uint32_t a;

	app_lock();
	a = ui_button(&app.ui, ev, now);
	app_unlock();
	return act(a);
}

static bool level_sample(int64_t now)
{
	int x, y;
	int16_t tilt;
	uint32_t a;

	level_at = now + LEVEL_SAMPLE_MS;
	if (read_front(&x, &y) != 0) {
		return false;
	}
	if (level_n == 0) {
		level_x = x * 16;
		level_y = y * 16;
	} else { /* about half a second */
		level_x += (x * 16 - level_x) / 5;
		level_y += (y * 16 - level_y) / 5;
	}
	if (level_n++ % LEVEL_DRAW_EVERY != 0) {
		return false;
	}
	app_lock();
	tilt = offset_tilt(level_x / 16, level_y / 16);
	a = ui_level_reading(&app.ui, tilt, now);
	bool changed = tilt != app.tilt || level_n == 1;

	app.tilt = tilt;
	app_unlock();
	return (a & UI_ACT_DRAW) && changed;
}

/* App writes. Returns true if the screen changed. */
static bool handle_effects(void)
{
	uint32_t fx, a = 0;
	int64_t now = k_uptime_get();

	app_lock();
	fx = effects;
	effects = 0;
	if (fx & SCT_FX_SAVE_VOTES) {
		save_votes_at = INT64_MAX; /* ble.c saved them */
	}
	if (fx & SCT_FX_LEVEL) {
		a |= ui_start_level(&app.ui, now);
	} else if (fx & SCT_FX_REDRAW) {
		a |= ui_data_changed(&app.ui, now);
	}
	app_unlock();

	if (fx & SCT_FX_RESET) {
		store_factory_reset();
	}
	if (fx & SCT_FX_IDENTIFY) {
		for (int i = 0; i < 3; i++) {
			draw(EPD_PARTIAL, true);
			draw(EPD_PARTIAL, false);
		}
	}
	if (fx & SCT_FX_SHIP) {
		k_msleep(500); /* let the write response out */
		ship();
	}
	return act(a);
}

static bool open_now(void)
{
	const struct sct_config *c = &app.tag.cfg;
	int minute;

	if (!app.time_known || c->open_min == c->close_min) {
		return true;
	}
	minute = (int)(((k_uptime_get() + app.clock_offset_ms) / MINUTE_MS) % 1440);
	if (c->open_min < c->close_min) {
		return minute >= c->open_min && minute < c->close_min;
	}
	return minute >= c->open_min || minute < c->close_min;
}

/* ---------------------------------------------------------------- start */
static uint32_t reset_cause;

uint8_t app_reset_cause_text(char *buf, int size)
{
	static const struct {
		uint32_t bit;
		const char *name;
	} names[] = {{RESET_PIN, "pin"}, {RESET_SOFTWARE, "software"}, {RESET_BROWNOUT, "brownout"},
		     {RESET_POR, "power-on"}, {RESET_WATCHDOG, "WATCHDOG"}, {RESET_DEBUG, "debugger"},
		     {RESET_LOW_POWER_WAKE, "wake from off"}, {RESET_CPU_LOCKUP, "LOCKUP"}};
	int n = 0;

	buf[0] = '\0';
	for (size_t i = 0; i < ARRAY_SIZE(names); i++) {
		if ((reset_cause & names[i].bit) && n < size) {
			n += snprintk(buf + n, size - n, "%s%s", n ? ", " : "", names[i].name);
		}
	}
	return n;
}

/* Out of System OFF: only a 2 s hold turns the tag on, so a knock in a bin doesn't */
static void check_wake_hold(void)
{
	int64_t end = k_uptime_get() + WAKE_HOLD_MS;

	if (!(reset_cause & RESET_LOW_POWER_WAKE)) {
		return;
	}
	k_msleep(30); /* debounce */
	while (k_uptime_get() < end) {
		if (!keys_pressed()) {
			power_down();
		}
		k_msleep(20);
	}
	k_msgq_purge(&key_queue); /* letting go is not a tap: `buttons` never saw the press */
}

static uint32_t make_tag_id(void)
{
	uint8_t hw[8] = {0};
	uint32_t id = 0;

	hwinfo_get_device_id(hw, sizeof(hw));
	for (int i = 0; i < 4; i++) {
		id |= (uint32_t)(hw[i] ^ hw[i + 4]) << (8 * i);
	}
	return id;
}

static const struct device *const wdt = DEVICE_DT_GET(DT_ALIAS(watchdog0));
static int wdt_channel = -1;

static void start_watchdog(void)
{
	const struct wdt_timeout_cfg cfg = {.window = {.max = WATCHDOG_MS}, .flags = WDT_FLAG_RESET_SOC};

	if (!device_is_ready(wdt)) {
		return;
	}
	wdt_channel = wdt_install_timeout(wdt, &cfg);
	if (wdt_channel >= 0 && wdt_setup(wdt, WDT_OPT_PAUSE_HALTED_BY_DBG) != 0) {
		wdt_channel = -1;
	}
}

static void start(void)
{
	bool reset_armed = false;
	int err;

	hwinfo_get_reset_cause(&reset_cause);
	hwinfo_clear_reset_cause();
	epd_init(); /* first: takes the panel's lines low */
	keys_init(on_keys);
	check_wake_hold();
	start_watchdog();

	sct_tag_init(&app.tag, make_tag_id());
	app.tilt = SCT_TILT_NONE;
	app.cal.mount.quarter = CONFIG_SCT_ACC_QUARTER;
	app.cal.mount.mirror = IS_ENABLED(CONFIG_SCT_ACC_MIRROR);
	app.cal.panel_quarter = DT_PROP(DT_NODELABEL(epd), panel_quarter);
	app.cal.panel_mirror = DT_PROP(DT_NODELABEL(epd), panel_mirror);

	err = crypto_init();
	if (err) {
		LOG_ERR("crypto failed (%d)", err);
	}
	err = store_init();
	err = err ? err : store_load(&app.tag, &app.cal, &reset_armed);
	if (err) {
		LOG_ERR("storage failed (%d)", err);
	}
	if (reset_armed) {
		/* Confirmed by taking the battery out; any other restart only cancels it */
		if (!(reset_cause & (RESET_SOFTWARE | RESET_PIN | RESET_WATCHDOG | RESET_DEBUG | RESET_CPU_LOCKUP))) {
			LOG_WRN("factory reset");
			store_factory_reset();
			sct_tag_factory_reset(&app.tag);
		} else {
			store_arm_reset(false);
		}
	}
	ui_init(&app.ui, &app.tag, k_uptime_get());

	battery_init();
	read_battery();
	battery_at = k_uptime_get() + BATTERY_EVERY_MS;
	if (accel_init(on_moved) == 0) {
		k_msleep(200); /* two samples at 12.5 Hz */
		settle();
	}

	err = ble_init();
	if (err) {
		LOG_ERR("Bluetooth failed (%d)", err);
	} else if (!boot_is_img_confirmed()) {
		/* An update that can't bring BLE up is never confirmed, and MCUboot takes the old image back */
		boot_write_img_confirmed();
	}
	LOG_INF("tag %08X ready", (unsigned int)app.tag.id);
}

int main(void)
{
	start();
	ble_refresh(false);
	draw(EPD_FULL, false);

	while (true) {
		int64_t now = k_uptime_get(), next = now + MAX_SLEEP_MS;
		uint32_t ev;
		bool dirty = false, full = false;

		app_lock();
		next = MIN(next, ui_deadline(&app.ui));
		app_unlock();
		next = MIN(next, btn_deadline(&buttons));
		next = MIN(next, MIN(MIN(settle_at, save_votes_at), MIN(battery_at, level_at)));

		/* Read and clear in one step, so nothing posted meanwhile is lost */
		k_event_wait(&events, EV_ALL, false, K_MSEC(MAX(next - now, 0)));
		ev = k_event_clear(&events, EV_ALL) & EV_ALL;
		now = k_uptime_get();
		if (wdt_channel >= 0) {
			wdt_feed(wdt, wdt_channel);
		}

		if (ev & EV_EFFECT) {
			dirty |= handle_effects();
		}

		struct key_change k;

		while (k_msgq_get(&key_queue, &k, K_NO_WAIT) == 0) {
			dirty |= button_event(btn_update(&buttons, orient_roles(k.pressed, app.rotation), k.at), now);
		}
		if (now >= btn_deadline(&buttons)) {
			dirty |= button_event(btn_update(&buttons, buttons.roles, now), now);
		}
		if (ev & EV_PRESS) {
			dirty |= button_event(injected, now);
		}
		if (now >= level_at) {
			dirty |= level_sample(now);
		}
		if (ev & EV_MOVED) {
			settle_at = now + SETTLE_MS;
		}
		if (now >= settle_at) {
			settle_at = INT64_MAX;
			if (settle()) {
				dirty = full = true;
			}
		}
		if (now >= battery_at) {
			bool was_low = app.battery <= BATTERY_LOW_PERCENT;

			battery_at = now + BATTERY_EVERY_MS;
			read_battery();
			dirty |= was_low != (app.battery <= BATTERY_LOW_PERCENT);
			if (app.battery <= BATTERY_LOW_PERCENT && save_votes_at != INT64_MAX) {
				save_votes();
			}
		}
		if (now >= save_votes_at) {
			save_votes();
		}

		uint32_t a;

		app_lock();
		a = ui_tick(&app.ui, now);
		app_unlock();
		dirty |= act(a);
		dirty |= (ev & EV_REDRAW) != 0;
		dirty |= now - last_full >= DAY_MS && app.ui.screen != UI_VOTING && app.ui.screen != UI_LEVEL;

		ble_refresh(!open_now());
		if (dirty) {
			draw(full ? EPD_FULL : EPD_PARTIAL, false);
		}
	}
	return 0;
}
