#include "ui.h"

#include <stdlib.h>
#include <string.h>

#define HOUR_MS (3600 * 1000)

static enum ui_screen home(const struct ui *ui)
{
	if (!ui->tag->claimed) {
		return UI_UNCLAIMED;
	}
	return ui->tag->route.id ? UI_LIVE : UI_IDLE;
}

static void drop_qr(struct ui *ui)
{
	ui->tag->qr_active = false;
	memset(ui->tag->qr_secret, 0, sizeof(ui->tag->qr_secret));
}

/* Leave whatever is on screen, with the clean-up that needs */
static uint32_t show(struct ui *ui, enum ui_screen screen, int64_t deadline)
{
	uint32_t act = UI_ACT_DRAW;

	if (ui->screen == UI_QR && screen != UI_QR) {
		drop_qr(ui);
	}
	if (ui->screen == UI_LEVEL && screen != UI_LEVEL) {
		act |= UI_ACT_LEVEL_STOP;
	}
	if (ui->screen == UI_RESET_ASK && screen != UI_RESET_ASK) {
		act |= UI_ACT_RESET_DISARM;
	}
	ui->screen = screen;
	ui->deadline = deadline;
	return act;
}

static uint32_t go_home(struct ui *ui)
{
	return show(ui, home(ui), INT64_MAX);
}

void ui_init(struct ui *ui, struct sct_tag *tag, int64_t now)
{
	memset(ui, 0, sizeof(*ui));
	ui->tag = tag;
	ui->hour_start = now;
	ui->screen = home(ui);
	ui->deadline = INT64_MAX;
}

int ui_cooldown_left(const struct ui *ui, int64_t now)
{
	return now >= ui->cooldown_until ? 0 : (int)((ui->cooldown_until - now + 999) / 1000);
}

static uint32_t start_vote(struct ui *ui, int step, int64_t now)
{
	const struct sct_tag *t = ui->tag;
	int g = t->route.grade + step;

	if (ui_cooldown_left(ui, now) > 0) {
		return show(ui, UI_COOLDOWN, now + UI_COOLDOWN_MS);
	}
	if (now - ui->hour_start >= HOUR_MS) {
		ui->hour_start = now;
		ui->hour_votes = 0;
	}
	if (ui->hour_votes >= t->cfg.hourly_cap) {
		return show(ui, UI_BUSY, now + UI_COOLDOWN_MS);
	}
	ui->vote_grade = g < 0 ? 0 : g >= t->scale.count ? t->scale.count - 1 : g;
	return show(ui, UI_VOTING, now + UI_VOTE_TIMEOUT_MS);
}

static uint32_t change_vote(struct ui *ui, int step, int64_t now)
{
	int g = ui->vote_grade + step;

	ui->deadline = now + UI_VOTE_TIMEOUT_MS;
	if (g < 0 || g >= ui->tag->scale.count) {
		return 0;
	}
	ui->vote_grade = g;
	return UI_ACT_DRAW;
}

static uint32_t submit_vote(struct ui *ui, int64_t now)
{
	sct_vote_add(ui->tag, ui->vote_grade);
	ui->hour_votes++;
	ui->cooldown_until = now + ui->tag->cfg.cooldown_s * 1000;
	return show(ui, UI_THANKS, now + UI_THANKS_MS) | UI_ACT_SAVE_VOTES;
}

static uint32_t show_qr(struct ui *ui, int64_t now)
{
	ui->tag->qr_active = true;
	ui->qr_step = now + UI_QR_STEP_MS;
	return show(ui, UI_QR, now + UI_QR_MS) | UI_ACT_NEW_QR;
}

uint32_t ui_start_level(struct ui *ui, int64_t now)
{
	ui->level_ref = SCT_TILT_NONE;
	return show(ui, UI_LEVEL, now + UI_LEVEL_IDLE_MS) | UI_ACT_LEVEL_START;
}

uint32_t ui_button(struct ui *ui, enum btn_event ev, int64_t now)
{
	if (ev == BTN_NONE || ui->screen == UI_OFF) {
		return 0;
	}
	/* Holds work everywhere except in the middle of a vote */
	if (ui->screen != UI_VOTING) {
		switch (ev) {
		case BTN_HOLD_QR:
			return show_qr(ui, now);
		case BTN_HOLD_LEVEL:
			return ui_start_level(ui, now);
		case BTN_HOLD_SHIP:
			return show(ui, UI_OFF, INT64_MAX) | UI_ACT_SHIP;
		case BTN_HOLD_RESET:
			return show(ui, UI_RESET_ASK, now + UI_RESET_ASK_MS) | UI_ACT_RESET_ARM;
		default:
			break;
		}
	}

	int step = ev == BTN_TAP_UP ? 1 : ev == BTN_TAP_DOWN ? -1 : 0;
	bool tap = step != 0 || ev == BTN_TAP_OK;

	if (!tap) {
		return 0;
	}
	switch (ui->screen) {
	case UI_LIVE:
		return start_vote(ui, step, now);
	case UI_VOTING:
		return step ? change_vote(ui, step, now) : submit_vote(ui, now);
	case UI_THANKS:
		return show(ui, UI_COOLDOWN, now + UI_COOLDOWN_MS);
	case UI_QR:
	case UI_LEVEL:
	case UI_RESET_ASK:
		return go_home(ui);
	default:
		return 0;
	}
}

uint32_t ui_tick(struct ui *ui, int64_t now)
{
	if (now >= ui->deadline) {
		return go_home(ui);
	}
	if (ui->screen == UI_QR && now >= ui->qr_step) {
		ui->qr_step = now + UI_QR_STEP_MS;
		return UI_ACT_DRAW;
	}
	return 0;
}

int64_t ui_deadline(const struct ui *ui)
{
	return ui->screen == UI_QR && ui->qr_step < ui->deadline ? ui->qr_step : ui->deadline;
}

uint32_t ui_data_changed(struct ui *ui, int64_t now)
{
	(void)now;
	switch (ui->screen) {
	case UI_OFF:
		return 0;
	case UI_LEVEL: /* the setter is still levelling */
		return 0;
	case UI_QR:
		/* Stays up through writes that don't use it, so the app can work while it shows; a claim ends it. */
		if (ui->tag->qr_active && !ui->tag->claimed) {
			return 0;
		}
		return go_home(ui);
	default:
		return go_home(ui);
	}
}

uint32_t ui_level_reading(struct ui *ui, int16_t tilt, int64_t now)
{
	if (ui->screen != UI_LEVEL) {
		return 0;
	}
	if (abs(tilt - ui->level_ref) >= UI_LEVEL_MOVE_TENTHS) {
		ui->level_ref = tilt;
		ui->deadline = now + UI_LEVEL_IDLE_MS;
	}
	return UI_ACT_DRAW;
}

enum sct_state ui_state(const struct ui *ui)
{
	switch (ui->screen) {
	case UI_QR:
		return SCT_STATE_PAIRING;
	case UI_LEVEL:
		return SCT_STATE_LEVEL;
	case UI_VOTING:
		return SCT_STATE_VOTING;
	default:
		return !ui->tag->claimed ? SCT_STATE_UNCLAIMED : ui->tag->route.id ? SCT_STATE_LIVE : SCT_STATE_IDLE;
	}
}
