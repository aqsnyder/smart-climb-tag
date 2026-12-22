/* The tag's hardware, one small file each. Every call here may block, and none may be used from an interrupt. */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "orient.h"
#include "tag.h"

/* ---- epd.c: the panel. All calls from the main thread or, with the app stopped, the shell. */
enum epd_mode { EPD_FULL, EPD_PARTIAL };
struct epd_timing { /* of the last refresh, for bring-up */
	uint16_t init_ms, write_ms, refresh_ms;
};
int epd_init(void);
/*
 * Show a picture in panel order (render_to_panel). A partial refresh is only possible after a full one in the same
 * boot; otherwise this does a full one. keep_on leaves the rail on for a quick next refresh: call epd_off() after.
 */
int epd_show(const uint8_t *panel, enum epd_mode mode, bool keep_on);
void epd_off(void);
void epd_forget(void); /* the next refresh is a full one */
void epd_timing_get(struct epd_timing *t);
/* Bring-up: rail and lines by hand. Returns the BUSY level, or a negative error. */
int epd_power(bool on);
int epd_busy(void);

/* ---- accel.c: raw mg in the sensor's own axes */
int accel_init(void (*moved)(void));
bool accel_present(void);
int accel_read(int *ax, int *ay, int *az);
/* Faster samples while levelling */
int accel_fast(bool fast);
void accel_off(void);

/* ---- battery.c */
int battery_init(void);
int battery_read_mv(void); /* or a negative error */
uint8_t battery_percent(int mv);
#define BATTERY_LOW_PERCENT 12

/* ---- keys.c: the four domes, debounced. Bit n = edge n down. */
int keys_init(void (*changed)(uint8_t pressed, int64_t at));
uint8_t keys_pressed(void);
/* Arm the domes as System OFF wake-up sources */
int keys_arm_wakeup(void);

/* ---- crypto.c: sct_hmac_sha256() from tag.h, and: */
int crypto_init(void);
int crypto_random(void *buf, size_t len);

/* ---- store.c: what survives a battery change (F-8) */
struct sct_cal {
	struct orient_mount mount; /* how the accelerometer sits */
	uint8_t panel_quarter;
	uint8_t panel_mirror;
	int16_t tilt_offset; /* tenths of a degree, subtracted from the reading */
	uint8_t reserved[2];
};
int store_init(void);
/* Fill tag and cal with what is stored; anything missing or implausible stays at its default */
int store_load(struct sct_tag *t, struct sct_cal *cal, bool *reset_armed);
/* parts: SCT_FX_SAVE_... bits */
int store_save(const struct sct_tag *t, uint32_t parts);
int store_save_cal(const struct sct_cal *cal);
int store_arm_reset(bool armed);
/* Gym key, route, scale, votes and settings. Keeps the calibration: it belongs to the board. */
int store_factory_reset(void);
