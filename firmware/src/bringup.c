/*
 * Bench commands (bringup.conf only): `sct ...` in the RTT shell. README.md has the order to run them in.
 */
#include <stdlib.h>
#include <string.h>

#include <app_version.h>
#include <zephyr/kernel.h>
#include <zephyr/shell/shell.h>
#include <zephyr/sys/reboot.h>

#include "app.h"
#include "render.h"

static uint8_t fb[LCD_BYTES], out[LCD_BYTES];

static int cmd_info(const struct shell *sh, size_t argc, char **argv)
{
	struct sct_info_wire w;
	char cause[80];

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	app_lock();
	app_info(&w);
	app_unlock();
	app_reset_cause_text(cause, sizeof(cause));
	shell_print(sh, "firmware   %s", APP_VERSION_STRING);
	shell_print(sh, "tag        %08X", (unsigned int)w.tag_id);
	shell_print(sh, "state      %u  flags 0x%02x", w.state, w.flags);
	shell_print(sh, "battery    %u mV, %u%%", w.battery_mv, w.battery);
	shell_print(sh, "up edge    %c", "NESW"[w.rotation & 3]);
	if (w.tilt == SCT_TILT_NONE) {
		shell_print(sh, "tilt       unknown");
	} else {
		shell_print(sh, "tilt       %d tenths of a degree", w.tilt);
	}
	shell_print(sh, "last reset %s", cause[0] ? cause : "power-on");
	return 0;
}

/* The gym hash of the test vectors' key (tools/vectors.json) */
static bool hmac_ok(void)
{
	uint8_t key[SCT_KEY_LEN], mac[32];
	static const uint8_t expect[2] = {0xca, 0x1a}; /* 0x1aca = 6858 */
	const struct sct_buf part = {"gym-id", 6};

	for (int i = 0; i < SCT_KEY_LEN; i++) {
		key[i] = i;
	}
	return sct_hmac_sha256(key, &part, 1, mac) == 0 && memcmp(mac, expect, sizeof(expect)) == 0;
}

static int report(const struct shell *sh, bool ok, const char *what, const char *hint)
{
	shell_fprintf(sh, ok ? SHELL_VT100_COLOR_GREEN : SHELL_VT100_COLOR_RED, "%s  %s%s%s\n", ok ? "PASS" : "FAIL",
		      what, ok ? "" : ": ", ok ? "" : hint);
	return ok ? 0 : 1;
}

static int cmd_selftest(const struct shell *sh, size_t argc, char **argv)
{
	int mv = battery_read_mv(), ax = 0, ay = 0, az = 0, failed = 0, mag2, err;
	uint8_t rnd[2][8];
	struct epd_timing t;
	char s[80];

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);

	snprintk(s, sizeof(s), "supply %d mV", mv);
	failed += report(sh, mv > 2200 && mv < 3600, s, "expected 2200 to 3600 (a fresh cell reads about 3000)");

	failed += report(sh, hmac_ok(), "HMAC-SHA256", "signed writes will be refused");
	err = crypto_random(rnd[0], 8) | crypto_random(rnd[1], 8);
	failed += report(sh, err == 0 && memcmp(rnd[0], rnd[1], 8) != 0, "random numbers", "no challenge, no QR");

	err = accel_read(&ax, &ay, &az);
	mag2 = ax * ax + ay * ay + az * az;
	snprintk(s, sizeof(s), "accelerometer x %d y %d z %d mg", ax, ay, az);
	failed += report(sh, err == 0 && mag2 > 800 * 800 && mag2 < 1200 * 1200, s,
			 accel_present() ? "should add up to about 1000 mg at rest"
					 : "no answer at I2C 0x18: check U2, R3, R4 (`i2c scan i2c20`)");

	failed += report(sh, keys_pressed() == 0, "no dome pressed", "a dome is held or shorted (`sct keys`)");

	app_hold_screen(true);
	render_test_pattern(fb);
	render_to_panel(fb, out, app.rotation, app.cal.panel_quarter, app.cal.panel_mirror);
	epd_forget();
	err = epd_show(out, EPD_FULL, false);
	epd_timing_get(&t);
	snprintk(s, sizeof(s), "e-paper full refresh, busy for %u ms", t.refresh_ms);
	failed += report(sh, err == 0 && t.refresh_ms > 300, s,
			 err ? "BUSY never went low: check J1, the panel tail and +EPD (TP3)"
			     : "BUSY never went high: panel not connected or not powered");
	shell_print(sh, "Look at the panel: it should show the test pattern. `sct app` brings the tag's screen back.");
	shell_print(sh, "%d failed", failed);
	return failed ? -EIO : 0;
}

/* ---------------------------------------------------------------- panel */
static int show(const struct shell *sh, enum epd_mode mode)
{
	struct epd_timing t;
	int err;

	app_hold_screen(true);
	err = epd_show(out, mode, false);
	epd_timing_get(&t);
	shell_print(sh, "%s: start %u ms, write %u ms, refresh %u ms", err ? "FAILED" : "ok", t.init_ms, t.write_ms,
		    t.refresh_ms);
	return err;
}

static int cmd_epd_pattern(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	render_test_pattern(fb);
	render_to_panel(fb, out, app.rotation, app.cal.panel_quarter, app.cal.panel_mirror);
	return show(sh, EPD_FULL);
}

static int cmd_epd_partial(const struct shell *sh, size_t argc, char **argv)
{
	static int n;

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	/* a black square that moves */
	render_test_pattern(fb);
	for (int y = 165; y < 185; y++) {
		memset(&fb[y * LCD_STRIDE + 6 + 2 * (n % 6)], 0xFF, 2);
	}
	n++;
	render_to_panel(fb, out, app.rotation, app.cal.panel_quarter, app.cal.panel_mirror);
	return show(sh, EPD_PARTIAL);
}

static int cmd_epd_fill(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	memset(out, strcmp(argv[1], "black") == 0 ? 0x00 : 0xFF, sizeof(out));
	return show(sh, EPD_FULL);
}

static int cmd_epd_power(const struct shell *sh, size_t argc, char **argv)
{
	bool on = strcmp(argv[1], "on") == 0;
	int err;

	ARG_UNUSED(argc);
	app_hold_screen(true);
	err = epd_power(on);
	shell_print(sh, "+EPD %s (%d). Measure TP3.%s", on ? "on" : "off", err,
		    on ? " Turn it off again before `sct app`." : "");
	return err;
}

static int cmd_epd_busy(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	shell_print(sh, "BUSY = %d (only means something with the rail on)", epd_busy());
	return 0;
}

static int cmd_epd_turn(const struct shell *sh, size_t argc, char **argv)
{
	struct sct_cal cal;
	int err;

	app_lock();
	app.cal.panel_quarter = atoi(argv[1]) & 3;
	app.cal.panel_mirror = argc > 2 && strcmp(argv[2], "mirror") == 0;
	cal = app.cal;
	app_unlock();
	err = store_save_cal(&cal);
	shell_print(sh, "stored (%d). For every tag: panel-quarter = <%u>;%s in the board's epd node", err,
		    cal.panel_quarter, cal.panel_mirror ? " panel-mirror;" : "");
	return cmd_epd_pattern(sh, 1, argv);
}

/* ---------------------------------------------------------------- accelerometer */
static int average(int *x, int *y, int *z)
{
	int sx = 0, sy = 0, sz = 0;

	accel_fast(true);
	k_msleep(60);
	for (int i = 0; i < 16; i++) {
		int ax, ay, az, err = accel_read(&ax, &ay, &az);

		if (err) {
			accel_fast(false);
			return err;
		}
		sx += ax;
		sy += ay;
		sz += az;
		k_msleep(25);
	}
	accel_fast(false);
	*x = sx / 16;
	*y = sy / 16;
	*z = sz / 16;
	return 0;
}

static int cmd_acc_read(const struct shell *sh, size_t argc, char **argv)
{
	int x, y, z, fx, fy, err = average(&x, &y, &z);

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	if (err) {
		shell_error(sh, "no reading (%d)", err);
		return err;
	}
	orient_map(&app.cal.mount, x, y, &fx, &fy);
	shell_print(sh, "sensor x %d y %d z %d mg; front view right %d, up %d mg; tilt %d tenths", x, y, z, fx, fy,
		    orient_tilt(fx, fy));
	return 0;
}

static int cmd_acc_up(const struct shell *sh, size_t argc, char **argv)
{
	static int reading[2][2];
	static bool have[2];
	int which = argv[1][0] == 'n' ? 0 : argv[1][0] == 'e' ? 1 : -1;
	int x, y, z, err;
	struct orient_mount m;
	struct sct_cal cal;

	ARG_UNUSED(argc);
	if (which < 0) {
		shell_error(sh, "n or e");
		return -EINVAL;
	}
	err = average(&x, &y, &z);
	if (err) {
		shell_error(sh, "no reading (%d)", err);
		return err;
	}
	reading[which][0] = x;
	reading[which][1] = y;
	have[which] = true;
	shell_print(sh, "%c up: x %d y %d z %d mg", which ? 'E' : 'N', x, y, z);
	if (!have[0] || !have[1]) {
		shell_print(sh, "Now stand the board on edge with %s up: sct acc up %s", which ? "N (SW2)" : "E (SW1)",
			    which ? "n" : "e");
		return 0;
	}
	have[0] = have[1] = false;
	if (!orient_solve_mount(reading[0], reading[1], &m)) {
		shell_error(sh, "these two don't fit. Hold the board upright and still, and do both again.");
		return -EINVAL;
	}
	app_lock();
	app.cal.mount = m;
	cal = app.cal;
	app_unlock();
	err = store_save_cal(&cal);
	shell_print(sh, "stored (%d): quarter %u, mirror %u. The same on every v0.2 board: make them the "
		    "defaults of SCT_ACC_QUARTER and SCT_ACC_MIRROR in Kconfig.",
		    err, m.quarter, m.mirror);
	return err;
}

static int cmd_acc_zero(const struct shell *sh, size_t argc, char **argv)
{
	int x, y, z, fx, fy, err = average(&x, &y, &z);
	struct sct_cal cal;
	int16_t t;

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	if (err) {
		return err;
	}
	orient_map(&app.cal.mount, x, y, &fx, &fy);
	t = orient_tilt(fx, fy);
	if (t == SCT_TILT_NONE || abs(t) > 100) {
		shell_error(sh, "not upright, or more than 10 degrees off");
		return -EINVAL;
	}
	app_lock();
	app.cal.tilt_offset = t;
	cal = app.cal;
	app_unlock();
	shell_print(sh, "this position is now 0.0 degrees (offset %d tenths)", t);
	return store_save_cal(&cal);
}

/* ---------------------------------------------------------------- the rest */
static int cmd_keys(const struct shell *sh, size_t argc, char **argv)
{
	uint8_t last = 0xFF;
	int64_t end = k_uptime_get() + 15000;

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	shell_print(sh, "press each dome (15 s): N = SW2, E = SW1, S = SW4, W = SW3");
	while (k_uptime_get() < end) {
		uint8_t k = keys_pressed();

		if (k != last) {
			shell_print(sh, "%c %c %c %c", k & 1 ? 'N' : '.', k & 2 ? 'E' : '.', k & 4 ? 'S' : '.',
				    k & 8 ? 'W' : '.');
			last = k;
		}
		k_msleep(10);
	}
	return 0;
}

static int cmd_press(const struct shell *sh, size_t argc, char **argv)
{
	static const struct {
		const char *name;
		enum btn_event ev;
	} map[] = {{"down", BTN_TAP_DOWN}, {"ok", BTN_TAP_OK},          {"up", BTN_TAP_UP},
		   {"qr", BTN_HOLD_QR},    {"level", BTN_HOLD_LEVEL}, {"ship", BTN_HOLD_SHIP},
		   {"reset", BTN_HOLD_RESET}};

	ARG_UNUSED(argc);
	for (size_t i = 0; i < ARRAY_SIZE(map); i++) {
		if (strcmp(argv[1], map[i].name) == 0) {
			app_press(map[i].ev);
			return 0;
		}
	}
	shell_error(sh, "down, ok, up, qr, level, ship or reset");
	return -EINVAL;
}

static int cmd_demo(const struct shell *sh, size_t argc, char **argv)
{
	static const char *const labels[] = {"VB", "V0", "V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10"};
	const struct sct_effect fx = {.fx = SCT_FX_REDRAW};

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	app_lock();
	if (app.tag.claimed) {
		app_unlock();
		shell_error(sh, "this tag is claimed; reset it first (`sct wipe`)");
		return -EPERM;
	}
	app.tag.claimed = true; /* with an all-zero key, in RAM only: gone after a restart */
	app.tag.scale.id = 1;
	app.tag.scale.count = ARRAY_SIZE(labels);
	for (size_t i = 0; i < ARRAY_SIZE(labels); i++) {
		memcpy(app.tag.scale.labels[i], labels[i], strlen(labels[i]));
	}
	app.tag.route = (struct sct_route){.id = 1, .scale_id = 1, .grade = 5, .colour = "ORANGE", .zone = "CAVE",
					   .initials = "AS", .year = 26, .month = 12, .day = 22};
	memcpy(app.tag.bins, (uint16_t[SCT_BINS]){0, 0, 0, 1, 4, 6, 9, 2, 1}, sizeof(app.tag.bins));
	app_unlock();
	app_hold_screen(false);
	app_effect(&fx);
	shell_print(sh, "demo route, not stored. Vote with the domes.");
	return 0;
}

static int cmd_app(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(sh);
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	app_hold_screen(false);
	return 0;
}

static int cmd_wipe(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	shell_print(sh, "erased (%d), restarting unclaimed", store_factory_reset());
	k_msleep(200);
	sys_reboot(SYS_REBOOT_COLD);
	return 0;
}

SHELL_STATIC_SUBCMD_SET_CREATE(epd_cmds,
	SHELL_CMD(pattern, NULL, "Test pattern, full refresh", cmd_epd_pattern),
	SHELL_CMD(partial, NULL, "Move a square, partial refresh; run it a few times", cmd_epd_partial),
	SHELL_CMD_ARG(fill, NULL, "white | black", cmd_epd_fill, 2, 0),
	SHELL_CMD_ARG(power, NULL, "on | off: the +EPD rail by hand", cmd_epd_power, 2, 0),
	SHELL_CMD(busy, NULL, "BUSY level", cmd_epd_busy),
	SHELL_CMD_ARG(turn, NULL, "<0-3> [mirror]: how the panel sits, if the pattern isn't upright", cmd_epd_turn, 2, 1),
	SHELL_SUBCMD_SET_END);

SHELL_STATIC_SUBCMD_SET_CREATE(acc_cmds,
	SHELL_CMD(read, NULL, "Average reading", cmd_acc_read),
	SHELL_CMD_ARG(up, NULL, "n | e: learn how the sensor sits, one edge at a time", cmd_acc_up, 2, 0),
	SHELL_CMD(zero, NULL, "Call this position level (on a level jig)", cmd_acc_zero),
	SHELL_SUBCMD_SET_END);

SHELL_STATIC_SUBCMD_SET_CREATE(sct_cmds,
	SHELL_CMD(selftest, NULL, "Check every part of the board", cmd_selftest),
	SHELL_CMD(info, NULL, "Tag ID, state, battery, last reset", cmd_info),
	SHELL_CMD(epd, &epd_cmds, "Panel", NULL),
	SHELL_CMD(acc, &acc_cmds, "Accelerometer", NULL),
	SHELL_CMD(keys, NULL, "Show the domes for 15 s", cmd_keys),
	SHELL_CMD_ARG(press, NULL, "down | ok | up | qr | level | ship | reset: as if pressed", cmd_press, 2, 0),
	SHELL_CMD(demo, NULL, "Show a route without the app", cmd_demo),
	SHELL_CMD(app, NULL, "Give the screen back to the tag", cmd_app),
	SHELL_CMD(wipe, NULL, "Factory reset now", cmd_wipe),
	SHELL_SUBCMD_SET_END);
SHELL_CMD_REGISTER(sct, &sct_cmds, "Tag bring-up", NULL);
