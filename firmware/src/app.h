/* Shared between main.c, ble.c and bringup.c. `app` may only be touched with app_lock() held. */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "hw.h"
#include "tag.h"
#include "ui.h"

struct app {
	struct sct_tag tag;
	struct ui ui;
	struct sct_cal cal;
	uint8_t rotation; /* edge that is up */
	int16_t tilt;     /* of the base, tenths of a degree, or SCT_TILT_NONE */
	int battery_mv;
	uint8_t battery;
	int64_t dfu_until; /* SMP open until then, 0 = closed */
	/* Local time in ms since 1970, minus uptime. Only while time_known. */
	int64_t clock_offset_ms;
	bool time_known;
};
extern struct app app;

void app_lock(void);
void app_unlock(void);

/* From ble.c, with the lock held: an accepted write has these effects (SCT_FX_...) */
void app_effect(const struct sct_effect *fx);
/* Flags byte for Info and the advert. Lock held. */
uint8_t app_flags(void);
bool app_dfu_open(void);
void app_info(struct sct_info_wire *w);

/* ---- ble.c */
int ble_init(void);
/* Bring the advert and notifications up to date. No lock held. `quiet`: outside open hours. */
void ble_refresh(bool quiet);
/* Stop the radio for ship mode */
void ble_stop(void);
bool ble_connected(void);

/* ---- main.c, for bringup.c */
/* Hand the panel to the shell (true) or back to the app */
void app_hold_screen(bool hold);
void app_redraw(void);
void app_press(enum btn_event ev);
uint8_t app_reset_cause_text(char *buf, int size);
