/* Draws every screen into a 200 x 200, 1-bit buffer. No hardware: the tests save the result as images. */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "ui.h"

#define LCD_W        200
#define LCD_H        200
#define LCD_STRIDE   (LCD_W / 8)
#define LCD_BYTES    (LCD_STRIDE * LCD_H)

/* What a screen needs beside the tag's data */
struct render_view {
	uint8_t battery;     /* percent */
	bool low_battery;
	int16_t tilt;        /* tenths of a degree, or SCT_TILT_NONE */
	int64_t now;
};

/* fb: row by row, most significant bit left, 1 = black */
void render_screen(uint8_t fb[LCD_BYTES], const struct ui *ui, const struct render_view *v);
/* Bring-up: border, corner marks, "UP" arrow, checkerboard and bars. Shows a mirrored or turned panel at once. */
void render_test_pattern(uint8_t fb[LCD_BYTES]);
/*
 * Turn the upright picture so it reads upright with edge `rotation` up, then into panel order (1 = white, as the
 * SSD1681 wants). panel_quarter and panel_mirror describe how the panel sits in the tag.
 */
void render_to_panel(const uint8_t fb[LCD_BYTES], uint8_t panel[LCD_BYTES], uint8_t rotation, uint8_t panel_quarter,
		     bool panel_mirror);
/* "V4.5", "6A/6A+", for a median times two */
void render_half_grade(const struct sct_scale *s, uint8_t median_x2, char *out, int size);
