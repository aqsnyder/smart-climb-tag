/* What the screen shows and what each press does (docs/tag-ui.md, docs/ble-protocol.md state machine). */
#pragma once

#include <stdint.h>

#include "buttons.h"
#include "tag.h"

enum ui_screen {
	UI_UNCLAIMED,
	UI_IDLE,
	UI_LIVE,
	UI_VOTING,
	UI_THANKS,
	UI_COOLDOWN,  /* pressed too soon */
	UI_BUSY,      /* hourly cap reached */
	UI_QR,
	UI_LEVEL,
	UI_RESET_ASK, /* take the battery out to confirm */
	UI_OFF,
};

#define UI_VOTE_TIMEOUT_MS   5000
#define UI_THANKS_MS         3000
#define UI_COOLDOWN_MS       3000
#define UI_QR_MS             60000
#define UI_QR_STEP_MS        10000 /* countdown bar */
#define UI_LEVEL_IDLE_MS     60000
#define UI_RESET_ASK_MS      60000
#define UI_LEVEL_MOVE_TENTHS 5

/* What the caller must do after an event */
#define UI_ACT_DRAW         0x01
#define UI_ACT_SAVE_VOTES   0x02 /* a vote came in; may be batched */
#define UI_ACT_NEW_QR       0x04 /* fill tag->qr_secret with random bytes before drawing */
#define UI_ACT_LEVEL_START  0x08
#define UI_ACT_LEVEL_STOP   0x10
#define UI_ACT_RESET_ARM    0x20 /* remember across a power cycle */
#define UI_ACT_RESET_DISARM 0x40
#define UI_ACT_SHIP         0x80

struct ui {
	struct sct_tag *tag;
	enum ui_screen screen;
	int64_t deadline;       /* when the current screen ends, INT64_MAX = never */
	int64_t qr_step;        /* next countdown redraw */
	int64_t cooldown_until;
	int64_t hour_start;
	uint16_t hour_votes;
	uint8_t vote_grade;
	int16_t level_ref;      /* tilt when the level timer last restarted */
};

void ui_init(struct ui *ui, struct sct_tag *tag, int64_t now);
uint32_t ui_button(struct ui *ui, enum btn_event ev, int64_t now);
/* Call at ui_deadline() */
uint32_t ui_tick(struct ui *ui, int64_t now);
int64_t ui_deadline(const struct ui *ui);
/* The app changed route, scale, votes or claim state */
uint32_t ui_data_changed(struct ui *ui, int64_t now);
/* LEVEL_BASE from the app */
uint32_t ui_start_level(struct ui *ui, int64_t now);
/* A new tilt reading while levelling */
uint32_t ui_level_reading(struct ui *ui, int16_t tilt, int64_t now);
/* Seconds until votes are taken again, 0 = now */
int ui_cooldown_left(const struct ui *ui, int64_t now);
enum sct_state ui_state(const struct ui *ui);
