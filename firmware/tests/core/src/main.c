#include <string.h>

#include <zephyr/ztest.h>

#include "buttons.h"
#include "orient.h"
#include "render.h"
#include "tag.h"
#include "ui.h"
#include "vectors.h"

static struct sct_tag tag;
static struct ui ui;
static struct sct_effect fx;

/* A tag claimed with the vectors' gym key, challenge loaded */
static void claimed_tag(void)
{
	sct_tag_init(&tag, VEC_TAG_ID);
	tag.claimed = true;
	memcpy(tag.key, VEC_GYM_KEY, 16);
	memcpy(tag.challenge, VEC_CHALLENGE, 8);
}

#define WRITE(target, vec) sct_tag_write(&tag, target, vec, sizeof(vec), &fx)
#define COMMAND(vec)       WRITE(SCT_TARGET_COMMAND, vec)

static void live_tag(void)
{
	claimed_tag();
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_0), SCT_OK);
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_OK);
}

/* ---------------------------------------------------------------- protocol (F-5, F-6, F-11) */
ZTEST(proto, test_scale_then_route)
{
	claimed_tag();
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_ERR_BAD_VALUE, "no scale yet");
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_0), SCT_OK);
	zassert_equal(fx.fx, SCT_FX_SAVE_SCALE | SCT_FX_REDRAW);
	zassert_equal(tag.scale.count, 12);
	zassert_mem_equal(tag.scale.labels[11], "V10", 4);

	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_OK);
	zassert_equal(tag.route.id, 1234);
	zassert_equal(tag.route.grade, 5);
	zassert_mem_equal(tag.route.colour, "ORANGE", 7);
	zassert_equal(tag.route.day, 8);
}

ZTEST(proto, test_other_scales_and_routes)
{
	claimed_tag();
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_2), SCT_OK);
	zassert_equal(tag.scale.count, 16);
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_1), SCT_OK);
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_1), SCT_OK);
	zassert_equal(tag.route.id, 65535);
	zassert_mem_equal(tag.route.zone, "SLAB LEFT 12", 12);
}

ZTEST(proto, test_edit_keeps_votes_new_route_clears)
{
	live_tag();
	tag.bins[4] = 3;
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_OK);
	zassert_equal(tag.bins[4], 3);
	zassert_false(fx.fx & SCT_FX_SAVE_VOTES);
	tag.route.id = 99;
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_OK);
	zassert_equal(tag.bins[4], 0);
	zassert_true(fx.fx & SCT_FX_SAVE_VOTES);
}

ZTEST(proto, test_scale_change_under_live_route)
{
	live_tag();
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_1), SCT_ERR_WRONG_STATE, "other scale");
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_0), SCT_OK, "same scale is a label fix");
	tag.bins[13] = 1;
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_0), SCT_ERR_WRONG_STATE, "would hide a voted grade");
}

ZTEST(proto, test_bad_signatures)
{
	uint8_t b[sizeof(VEC_ROUTE_0)];

	live_tag();
	for (size_t i = 0; i < sizeof(b); i++) { /* any flipped bit, payload or signature */
		memcpy(b, VEC_ROUTE_0, sizeof(b));
		b[i] ^= 0x10;
		zassert_equal(WRITE(SCT_TARGET_ROUTE, b), SCT_ERR_BAD_SIGNATURE, "byte %d", (int)i);
		zassert_equal(fx.fx, 0);
	}
	tag.challenge[0] ^= 1;
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_ERR_BAD_SIGNATURE, "replay");
	tag.challenge[0] ^= 1;
	tag.id ^= 1;
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_ERR_BAD_SIGNATURE, "other tag");
	tag.id ^= 1;
	tag.key[0] ^= 1;
	zassert_equal(WRITE(SCT_TARGET_ROUTE, VEC_ROUTE_0), SCT_ERR_BAD_SIGNATURE, "other gym");
}

ZTEST(proto, test_lengths_and_opcodes)
{
	const uint8_t unknown[9] = {0x7F}, zero[9] = {0};

	live_tag();
	zassert_equal(sct_tag_write(&tag, SCT_TARGET_ROUTE, VEC_ROUTE_0, sizeof(VEC_ROUTE_0) - 1, &fx),
		      SCT_ERR_BAD_LENGTH);
	zassert_equal(sct_tag_write(&tag, SCT_TARGET_COMMAND, NULL, 0, &fx), SCT_ERR_BAD_LENGTH);
	zassert_equal(sct_tag_write(&tag, SCT_TARGET_COMMAND, VEC_CMD_RETIRE, 3, &fx), SCT_ERR_BAD_LENGTH);
	zassert_equal(COMMAND(unknown), SCT_ERR_UNKNOWN_OPCODE);
	zassert_equal(COMMAND(zero), SCT_ERR_UNKNOWN_OPCODE);
}

ZTEST(proto, test_commands)
{
	live_tag();
	zassert_equal(COMMAND(VEC_CMD_IDENTIFY), SCT_OK);
	zassert_equal(fx.fx, SCT_FX_IDENTIFY);
	zassert_equal(COMMAND(VEC_CMD_SET_TIME), SCT_OK);
	zassert_equal(fx.unix_utc, 1798000000);
	zassert_equal(fx.tz_offset_min, -300);
	zassert_equal(COMMAND(VEC_CMD_SET_CONFIG), SCT_OK);
	zassert_equal(tag.cfg.hourly_cap, 120);
	zassert_equal(tag.cfg.open_min, 360);
	zassert_equal(tag.cfg.close_min, 1380);
	zassert_equal(fx.fx, SCT_FX_SAVE_CFG | SCT_FX_REDRAW);
	zassert_equal(COMMAND(VEC_CMD_SET_CONFIG), SCT_OK);
	zassert_equal(fx.fx, 0, "same settings again: no wear, no flicker");
	zassert_equal(COMMAND(VEC_CMD_DFU_ENABLE), SCT_OK);
	zassert_equal(fx.fx, SCT_FX_DFU);
	zassert_equal(COMMAND(VEC_CMD_SHIP_MODE), SCT_OK);
	zassert_equal(fx.fx, SCT_FX_SHIP);
	zassert_equal(COMMAND(VEC_CMD_LEVEL_BASE), SCT_OK);
	zassert_equal(fx.fx, SCT_FX_LEVEL);

	tag.bins[5] = 7;
	zassert_equal(COMMAND(VEC_CMD_CLEAR_VOTES), SCT_OK);
	zassert_equal(sct_votes_total(tag.bins), 0);
	zassert_equal(tag.route.id, 1234);
	tag.route.id = 1;
	zassert_equal(COMMAND(VEC_CMD_RETIRE), SCT_ERR_ROUTE_MISMATCH);
	tag.route.id = 1234;
	zassert_equal(COMMAND(VEC_CMD_RETIRE), SCT_OK);
	zassert_equal(tag.route.id, 0);
	zassert_equal(COMMAND(VEC_CMD_RETIRE), SCT_ERR_WRONG_STATE);

	zassert_equal(COMMAND(VEC_CMD_FACTORY_RESET), SCT_OK);
	zassert_false(tag.claimed);
	zassert_equal(tag.id, VEC_TAG_ID);
	zassert_equal(COMMAND(VEC_CMD_IDENTIFY), SCT_ERR_WRONG_STATE, "unclaimed");
}

ZTEST(proto, test_claim_and_rekey)
{
	char text[SCT_QR_TEXT_LEN + 1];

	sct_tag_init(&tag, VEC_TAG_ID);
	memcpy(tag.challenge, VEC_CHALLENGE, 8);
	zassert_equal(COMMAND(VEC_CLAIM), SCT_ERR_NOT_PAIRING);
	memcpy(tag.qr_secret, VEC_QR_SECRET, 16);
	tag.qr_active = true;
	sct_qr_text(&tag, text);
	zassert_str_equal(text, VEC_QR_TEXT);

	tag.qr_secret[0] ^= 1;
	zassert_equal(COMMAND(VEC_CLAIM), SCT_ERR_BAD_SIGNATURE, "old QR");
	tag.qr_secret[0] ^= 1;
	zassert_equal(COMMAND(VEC_CLAIM), SCT_OK);
	zassert_true(tag.claimed);
	zassert_mem_equal(tag.key, VEC_GYM_KEY, 16);
	zassert_false(tag.qr_active, "one use");
	zassert_equal(sct_gym_hash(&tag), VEC_GYM_HASH);
	zassert_equal(COMMAND(VEC_CLAIM), SCT_ERR_WRONG_STATE, "already claimed");

	zassert_equal(COMMAND(VEC_REKEY), SCT_OK);
	zassert_mem_equal(tag.key, VEC_NEW_GYM_KEY, 16);
}

ZTEST(proto, test_advert_votes_encoding)
{
	struct sct_advert_wire ad;
	struct sct_votes_wire v;

	live_tag();
	memcpy(tag.bins, VEC_VOTES[0].bins, sizeof(tag.bins));
	sct_advert_encode(&tag, sct_gym_hash(&tag), 87, 0, &ad);
	/* The vector is a codec case: 23 votes can't have a half-grade median. These votes give 5, not 5.5. */
	zassert_equal(ad.median_x2, 10);
	ad.median_x2 = 11;
	zassert_mem_equal(&ad, VEC_ADVERT_0, sizeof(ad));

	for (size_t i = 0; i < ARRAY_SIZE(VEC_VOTES); i++) {
		memcpy(tag.bins, VEC_VOTES[i].bins, sizeof(tag.bins));
		zassert_equal(sct_votes_median_x2(tag.bins), VEC_VOTES[i].median_x2);
		sct_votes_encode(&tag, &v);
		zassert_mem_equal(&v, VEC_VOTES[i].hex, sizeof(v), "histogram %d", (int)i);
	}

	sct_tag_init(&tag, VEC_TAG_ID);
	sct_advert_encode(&tag, 0, 100, SCT_FLAG_PAIRING, &ad);
	zassert_mem_equal(&ad, VEC_ADVERT_1, sizeof(ad));
}

ZTEST(proto, test_info_layout)
{
	const struct sct_info_wire w = {.version = 1, .fw = {0, 1, 0}, .tag_id = VEC_TAG_ID,
					.state = SCT_STATE_LIVE, .battery = 87, .battery_mv = 2950, .tilt = -35,
					.rotation = 1, .uptime_s = 86400};

	zassert_mem_equal(&w, VEC_INFO, sizeof(w));
}

ZTEST(proto, test_drift_and_hidden_median)
{
	live_tag(); /* setter says index 5 */
	tag.bins[7] = 4;
	zassert_equal(sct_public_median_x2(&tag), SCT_NONE, "4 votes of 5 (D-5)");
	zassert_false(sct_drift(&tag));
	tag.bins[7] = 5;
	zassert_equal(sct_public_median_x2(&tag), 14);
	zassert_true(sct_drift(&tag));
	tag.bins[5] = 5;
	zassert_equal(sct_public_median_x2(&tag), 12);
	zassert_true(sct_drift(&tag));
	tag.bins[5] = 6;
	zassert_false(sct_drift(&tag));
}

/* ---------------------------------------------------------------- buttons */
ZTEST(buttons, test_tap_on_release)
{
	struct buttons b = {0};

	zassert_equal(btn_update(&b, SCT_ROLE_UP, 0), BTN_NONE);
	zassert_equal(btn_deadline(&b), INT64_MAX, "holding only UP does nothing");
	zassert_equal(btn_update(&b, 0, 120), BTN_TAP_UP);
	btn_update(&b, SCT_ROLE_OK, 200);
	zassert_equal(btn_update(&b, 0, 300), BTN_TAP_OK);
	btn_update(&b, SCT_ROLE_DOWN, 400);
	zassert_equal(btn_update(&b, 0, 500), BTN_TAP_DOWN);
}

ZTEST(buttons, test_holds)
{
	static const struct {
		uint8_t roles;
		int ms;
		enum btn_event ev;
	} cases[] = {{SCT_ROLE_OK, 2000, BTN_HOLD_QR},
		     {SCT_ROLE_DOWN | SCT_ROLE_UP, 3000, BTN_HOLD_LEVEL},
		     {SCT_ROLE_OK | SCT_ROLE_DOWN, 5000, BTN_HOLD_SHIP},
		     {SCT_ROLE_OK | SCT_ROLE_UP, 10000, BTN_HOLD_RESET}};

	for (size_t i = 0; i < ARRAY_SIZE(cases); i++) {
		struct buttons b = {0};
		uint8_t first = cases[i].roles & -cases[i].roles;

		btn_update(&b, first, 1000);
		btn_update(&b, cases[i].roles, 1050); /* the second button lands a little later */
		int64_t at = (first == cases[i].roles ? 1000 : 1050) + cases[i].ms;

		zassert_equal(btn_deadline(&b), at);
		zassert_equal(btn_update(&b, cases[i].roles, at - 1), BTN_NONE);
		zassert_equal(btn_update(&b, cases[i].roles, at), cases[i].ev);
		zassert_equal(btn_update(&b, cases[i].roles, at + 9000), BTN_NONE, "once per press");
		zassert_equal(btn_update(&b, 0, at + 9100), BTN_NONE, "no tap after a hold");
	}
}

ZTEST(buttons, test_chord_released_early_is_nothing)
{
	struct buttons b = {0};

	btn_update(&b, SCT_ROLE_OK, 0);
	btn_update(&b, SCT_ROLE_OK | SCT_ROLE_UP, 50);
	zassert_equal(btn_update(&b, SCT_ROLE_OK, 500), BTN_NONE);
	zassert_equal(btn_deadline(&b), INT64_MAX, "the left-over OK must not open the QR");
	zassert_equal(btn_update(&b, 0, 9000), BTN_NONE);
}

ZTEST(buttons, test_release_without_a_press)
{
	struct buttons b = {0};

	zassert_equal(btn_update(&b, 0, 10), BTN_NONE, "the finger that woke the tag lets go");
	btn_update(&b, SCT_ROLE_OK, 500);
	zassert_equal(btn_update(&b, 0, 600), BTN_TAP_OK, "the next press counts");
}

ZTEST(buttons, test_late_events_keep_their_time)
{
	struct buttons b = {0};

	/* both changes read after a slow refresh */
	btn_update(&b, SCT_ROLE_OK, 1000);
	zassert_equal(btn_update(&b, 0, 1100), BTN_TAP_OK);
	btn_update(&b, SCT_ROLE_OK, 2000);
	zassert_equal(btn_update(&b, 0, 4100), BTN_HOLD_QR);
}

/* ---------------------------------------------------------------- orientation (P-9) */
ZTEST(orient, test_rotation_and_roles)
{
	/* "Up" reading for each edge in the front view */
	static const int up[4][2] = {{0, 1000}, {1000, 0}, {0, -1000}, {-1000, 0}};

	for (uint8_t e = 0; e < 4; e++) {
		zassert_equal(orient_rotation(up[e][0], up[e][1], (e + 2) & 3), e);
		zassert_equal(orient_tilt(up[e][0], up[e][1]), 0);
		zassert_equal(orient_roles(BIT(e), e), SCT_ROLE_OK, "top");
		zassert_equal(orient_roles(BIT((e + 1) & 3), e), SCT_ROLE_UP, "right");
		zassert_equal(orient_roles(BIT((e + 2) & 3), e), SCT_ROLE_OK, "bottom");
		zassert_equal(orient_roles(BIT((e + 3) & 3), e), SCT_ROLE_DOWN, "left");
	}
}

ZTEST(orient, test_hysteresis_and_flat)
{
	zassert_equal(orient_rotation(766, 643, 0), 0, "50 degrees: keep");
	zassert_equal(orient_rotation(866, 500, 0), 1, "60 degrees: turn");
	zassert_equal(orient_rotation(766, 643, 1), 1);
	zassert_equal(orient_rotation(200, 100, 3), 3, "roof: keep the last one");
	zassert_equal(orient_tilt(200, 100), SCT_TILT_NONE);
}

ZTEST(orient, test_tilt_sign)
{
	/* Tag turned 5 degrees clockwise: "up" is 5 degrees anticlockwise of the N edge, x negative */
	zassert_within(orient_tilt(-87, 996), 50, 1);
	zassert_within(orient_tilt(87, 996), -50, 1);
	zassert_within(orient_tilt(996, 87), 50, 1, "same with E up");
	zassert_within(orient_tilt(-87 / 2, 996 / 2), 50, 6, "a 60 degree overhang reads the same");
}

ZTEST(orient, test_mount_solver)
{
	for (uint8_t k = 0; k < 8; k++) {
		struct orient_mount m = {.quarter = k & 3, .mirror = k >> 2}, got;
		int n[2] = {0}, e[2] = {0};

		/* find the raw readings this mount gives with N up and E up */
		for (int s = 0; s < 4; s++) {
			int a[2] = {s == 0 ? 990 : s == 2 ? -990 : 40, s == 1 ? 990 : s == 3 ? -990 : -30}, x, y;

			orient_map(&m, a[0], a[1], &x, &y);
			if (y > 900) {
				memcpy(n, a, sizeof(n));
			}
			if (x > 900) {
				memcpy(e, a, sizeof(e));
			}
		}
		zassert_true(orient_solve_mount(n, e, &got));
		zassert_equal(got.quarter, m.quarter);
		zassert_equal(got.mirror, m.mirror);
	}
	struct orient_mount got;

	zassert_false(orient_solve_mount((int[2]){0, 990}, (int[2]){0, 990}, &got), "same reading twice");
	zassert_false(orient_solve_mount((int[2]){0, 50}, (int[2]){50, 0}, &got), "lying flat");
}

/* ---------------------------------------------------------------- screens and votes (F-4, F-7) */
static void live_ui(void)
{
	live_tag();
	ui_init(&ui, &tag, 0);
	zassert_equal(ui.screen, UI_LIVE);
}

ZTEST(ui, test_agree_is_two_presses)
{
	live_ui();
	zassert_equal(ui_button(&ui, BTN_TAP_OK, 1000), UI_ACT_DRAW);
	zassert_equal(ui.screen, UI_VOTING);
	zassert_equal(ui_state(&ui), SCT_STATE_VOTING);
	zassert_equal(ui_button(&ui, BTN_TAP_OK, 2000), UI_ACT_DRAW | UI_ACT_SAVE_VOTES);
	zassert_equal(tag.bins[5], 1);
	zassert_equal(ui.screen, UI_THANKS);
	zassert_equal(ui_deadline(&ui), 5000);
	zassert_equal(ui_tick(&ui, 5000), UI_ACT_DRAW);
	zassert_equal(ui.screen, UI_LIVE);
}

ZTEST(ui, test_harder_softer_and_limits)
{
	live_ui();
	ui_button(&ui, BTN_TAP_UP, 0);
	zassert_equal(ui.vote_grade, 6);
	for (int i = 0; i < 20; i++) {
		ui_button(&ui, BTN_TAP_UP, 10);
	}
	zassert_equal(ui.vote_grade, 11, "top of the scale");
	for (int i = 0; i < 20; i++) {
		ui_button(&ui, BTN_TAP_DOWN, 20);
	}
	zassert_equal(ui.vote_grade, 0);
	zassert_equal(ui_button(&ui, BTN_TAP_DOWN, 30), 0, "nothing to redraw");
	zassert_equal(ui_deadline(&ui), 30 + UI_VOTE_TIMEOUT_MS, "but the timer restarts");
	ui_tick(&ui, 30 + UI_VOTE_TIMEOUT_MS);
	zassert_equal(ui.screen, UI_LIVE);
	zassert_equal(sct_votes_total(tag.bins), 0, "a timeout is not a vote");
}

ZTEST(ui, test_cooldown_and_hourly_cap)
{
	live_ui();
	tag.cfg.hourly_cap = 2;
	ui_button(&ui, BTN_TAP_OK, 0);
	ui_button(&ui, BTN_TAP_OK, 0);
	ui_tick(&ui, UI_THANKS_MS);
	ui_button(&ui, BTN_TAP_OK, 4000);
	zassert_equal(ui.screen, UI_COOLDOWN);
	zassert_equal(ui_cooldown_left(&ui, 4000), 6);
	ui_tick(&ui, 7000);
	ui_button(&ui, BTN_TAP_OK, 10000);
	zassert_equal(ui.screen, UI_VOTING);
	ui_button(&ui, BTN_TAP_OK, 10000);
	ui_tick(&ui, 13000);
	ui_button(&ui, BTN_TAP_OK, 30000);
	zassert_equal(ui.screen, UI_BUSY);
	ui_tick(&ui, 33000);
	ui_button(&ui, BTN_TAP_OK, 3600 * 1000);
	zassert_equal(ui.screen, UI_VOTING, "a new hour");
	zassert_equal(sct_votes_total(tag.bins), 2);
}

ZTEST(ui, test_qr_lifetime)
{
	sct_tag_init(&tag, VEC_TAG_ID);
	ui_init(&ui, &tag, 0);
	zassert_equal(ui.screen, UI_UNCLAIMED);
	zassert_equal(ui_button(&ui, BTN_TAP_OK, 0), 0, "no voting on an unclaimed tag");
	zassert_equal(ui_button(&ui, BTN_HOLD_QR, 0), UI_ACT_DRAW | UI_ACT_NEW_QR);
	zassert_true(tag.qr_active);
	memcpy(tag.qr_secret, VEC_QR_SECRET, 16);
	zassert_equal(ui_deadline(&ui), UI_QR_STEP_MS);
	zassert_equal(ui_tick(&ui, UI_QR_STEP_MS), UI_ACT_DRAW);
	zassert_true(tag.qr_active);
	ui_tick(&ui, UI_QR_MS);
	zassert_equal(ui.screen, UI_UNCLAIMED);
	zassert_false(tag.qr_active);
	zassert_equal(tag.qr_secret[0], 0, "forgotten");

	ui_button(&ui, BTN_HOLD_QR, 100000);
	memcpy(tag.qr_secret, VEC_QR_SECRET, 16);
	memcpy(tag.challenge, VEC_CHALLENGE, 8);
	zassert_equal(COMMAND(VEC_CLAIM), SCT_OK);
	zassert_equal(ui_data_changed(&ui, 101000), UI_ACT_DRAW);
	zassert_equal(ui.screen, UI_IDLE);
}

ZTEST(ui, test_app_write_ends_a_vote)
{
	live_ui();
	ui_button(&ui, BTN_TAP_UP, 0);
	zassert_equal(COMMAND(VEC_CMD_RETIRE), SCT_OK);
	ui_data_changed(&ui, 10);
	zassert_equal(ui.screen, UI_IDLE);
	zassert_equal(ui_button(&ui, BTN_TAP_OK, 20), 0);
	zassert_equal(sct_votes_total(tag.bins), 0);
}

ZTEST(ui, test_level_mode)
{
	live_ui();
	zassert_equal(ui_button(&ui, BTN_HOLD_LEVEL, 0), UI_ACT_DRAW | UI_ACT_LEVEL_START);
	ui_level_reading(&ui, 80, 1000);
	zassert_equal(ui_deadline(&ui), 1000 + UI_LEVEL_IDLE_MS);
	ui_level_reading(&ui, 82, 30000);
	zassert_equal(ui_deadline(&ui), 1000 + UI_LEVEL_IDLE_MS, "noise does not keep it open");
	ui_level_reading(&ui, 40, 31000);
	zassert_equal(ui_deadline(&ui), 31000 + UI_LEVEL_IDLE_MS);
	zassert_equal(ui_button(&ui, BTN_TAP_OK, 32000), UI_ACT_DRAW | UI_ACT_LEVEL_STOP);
	zassert_equal(ui.screen, UI_LIVE);
}

ZTEST(ui, test_reset_and_ship)
{
	live_ui();
	zassert_equal(ui_button(&ui, BTN_HOLD_RESET, 0), UI_ACT_DRAW | UI_ACT_RESET_ARM);
	zassert_equal(ui_button(&ui, BTN_TAP_DOWN, 100), UI_ACT_DRAW | UI_ACT_RESET_DISARM);
	ui_button(&ui, BTN_HOLD_RESET, 200);
	zassert_equal(ui_tick(&ui, 200 + UI_RESET_ASK_MS), UI_ACT_DRAW | UI_ACT_RESET_DISARM);
	zassert_equal(ui_button(&ui, BTN_HOLD_SHIP, 0), UI_ACT_DRAW | UI_ACT_SHIP);
	zassert_equal(ui.screen, UI_OFF);
	zassert_equal(ui_button(&ui, BTN_TAP_OK, 1), 0);
}

/* ---------------------------------------------------------------- renderer */
static int ink(const uint8_t *fb)
{
	int n = 0;

	for (int i = 0; i < LCD_BYTES; i++) {
		n += __builtin_popcount(fb[i]);
	}
	return n;
}

ZTEST(render, test_every_screen_draws)
{
	static uint8_t fb[LCD_BYTES], prev[LCD_BYTES];
	struct render_view v = {.battery = 50, .tilt = 12, .now = 0};

	live_ui();
	for (int s = UI_UNCLAIMED; s <= UI_OFF; s++) {
		ui.screen = s;
		render_screen(fb, &ui, &v);
		zassert_true(ink(fb) > 300, "screen %d is nearly blank", s);
		zassert_true(memcmp(fb, prev, sizeof(fb)) != 0);
		memcpy(prev, fb, sizeof(fb));
	}
}

ZTEST(render, test_half_grades)
{
	char s[24];

	live_tag();
	render_half_grade(&tag.scale, 11, s, sizeof(s));
	zassert_str_equal(s, "V4.5");
	render_half_grade(&tag.scale, 10, s, sizeof(s));
	zassert_str_equal(s, "V4");
	render_half_grade(&tag.scale, 1, s, sizeof(s));
	zassert_str_equal(s, "VB/V0");
	render_half_grade(&tag.scale, 21, s, sizeof(s));
	zassert_str_equal(s, "V9.5");
	claimed_tag();
	zassert_equal(WRITE(SCT_TARGET_SCALE, VEC_SCALE_2), SCT_OK);
	render_half_grade(&tag.scale, 7, s, sizeof(s));
	zassert_str_equal(s, "6A/6A+");
}

ZTEST(render, test_panel_rotation)
{
	static uint8_t fb[LCD_BYTES], out[LCD_BYTES];
	/* where the top left pixel of the upright picture lands, per rotation: x, y */
	static const int at[4][2] = {{0, 0}, {199, 0}, {199, 199}, {0, 199}};

	memset(fb, 0, sizeof(fb));
	fb[0] = 0x80;
	for (int r = 0; r < 4; r++) {
		render_to_panel(fb, out, r, 0, false);
		zassert_equal(ink(out), LCD_W * LCD_H - 1);
		zassert_equal(out[at[r][1] * LCD_STRIDE + at[r][0] / 8] & (0x80 >> (at[r][0] % 8)), 0, "rotation %d",
			      r);
	}
	render_to_panel(fb, out, 0, 0, true);
	zassert_equal(out[LCD_STRIDE - 1] & 1, 0, "mirrored");
}

ZTEST_SUITE(proto, NULL, NULL, NULL, NULL, NULL);
ZTEST_SUITE(buttons, NULL, NULL, NULL, NULL, NULL);
ZTEST_SUITE(orient, NULL, NULL, NULL, NULL, NULL);
ZTEST_SUITE(ui, NULL, NULL, NULL, NULL, NULL);
ZTEST_SUITE(render, NULL, NULL, NULL, NULL, NULL);
