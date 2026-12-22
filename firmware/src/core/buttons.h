/* Turns button roles over time into taps and holds (docs/tag-ui.md, Button map). */
#pragma once

#include <stdbool.h>
#include <stdint.h>

enum btn_event {
	BTN_NONE,
	BTN_TAP_DOWN,
	BTN_TAP_OK,
	BTN_TAP_UP,
	BTN_HOLD_QR,    /* OK 2 s */
	BTN_HOLD_LEVEL, /* DOWN + UP 3 s */
	BTN_HOLD_SHIP,  /* OK + DOWN 5 s */
	BTN_HOLD_RESET, /* OK + UP 10 s */
};

#define BTN_HOLD_QR_MS    2000
#define BTN_HOLD_LEVEL_MS 3000
#define BTN_HOLD_SHIP_MS  5000
#define BTN_HOLD_RESET_MS 10000

struct buttons {
	uint8_t roles;  /* down now */
	uint8_t peak;   /* every role seen in this press */
	bool used;      /* this press already gave its event */
	int64_t since;  /* when `roles` last grew */
};

/*
 * Feed the debounced state. Call on every change, and again at btn_deadline() while something is held. A tap is
 * reported on release, so a two-button hold never starts a vote on the way.
 */
enum btn_event btn_update(struct buttons *b, uint8_t roles, int64_t now);
/* When btn_update() must be called again, or INT64_MAX */
int64_t btn_deadline(const struct buttons *b);
