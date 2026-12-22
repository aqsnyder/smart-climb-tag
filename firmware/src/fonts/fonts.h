#pragma once

#include <stdint.h>

struct glyph {
	uint32_t offset;
	uint8_t w, h;
	int8_t x, y; /* top left corner from the pen on the baseline, y down */
	uint8_t advance;
};

struct font {
	const uint8_t *bits;
	const struct glyph *glyphs; /* U+0020..U+007E, then U+00A0..U+00FF if latin1 */
	uint8_t cap_height;
	uint8_t latin1;
};

extern const struct font font_grade_l, font_grade_m, font_grade_s, font_title, font_bold, font_text;
