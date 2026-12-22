#include "render.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../fonts/fonts.h"
#include "orient.h"
#include "qrcodegen.h"

#define MARGIN 8

/* ---------------------------------------------------------------- drawing */
struct canvas {
	uint8_t *fb;
	bool white; /* draw white instead of black */
};

static void px(struct canvas *c, int x, int y)
{
	if (x < 0 || y < 0 || x >= LCD_W || y >= LCD_H) {
		return;
	}
	if (c->white) {
		c->fb[y * LCD_STRIDE + x / 8] &= ~(0x80 >> (x % 8));
	} else {
		c->fb[y * LCD_STRIDE + x / 8] |= 0x80 >> (x % 8);
	}
}

static void rect(struct canvas *c, int x, int y, int w, int h)
{
	for (int j = y; j < y + h; j++) {
		for (int i = x; i < x + w; i++) {
			px(c, i, j);
		}
	}
}

static void frame(struct canvas *c, int x, int y, int w, int h, int t)
{
	rect(c, x, y, w, t);
	rect(c, x, y + h - t, w, t);
	rect(c, x, y, t, h);
	rect(c, x + w - t, y, t, h);
}

/* A triangle of half-width n: dir -1 points up, +1 points down. (x, y) is the middle. */
static void arrow_v(struct canvas *c, int x, int y, int n, int dir)
{
	for (int i = 0; i <= n; i++) {
		int row = dir < 0 ? y - n / 2 + i : y + n / 2 - i;

		rect(c, x - i, row, 2 * i + 1, 1);
	}
}

static void line(struct canvas *c, int x0, int y0, int x1, int y1, int t)
{
	int dx = x1 - x0, dy = y1 - y0;
	int n = abs(dx) > abs(dy) ? abs(dx) : abs(dy);

	for (int i = 0; i <= n; i++) {
		rect(c, x0 + (n ? dx * i / n : 0) - t / 2, y0 + (n ? dy * i / n : 0) - t / 2, t, t);
	}
}

static void check_mark(struct canvas *c, int x, int y, int n, int t)
{
	line(c, x - n, y, x - n / 3, y + 2 * n / 3, t);
	line(c, x - n / 3, y + 2 * n / 3, x + n, y - 2 * n / 3, t);
}

/* Next character as Latin-1; anything the fonts don't have becomes '?' */
static uint8_t next_char(const char **s)
{
	const uint8_t *p = (const uint8_t *)*s;

	if (p[0] < 0x80) {
		*s += 1;
		return p[0];
	}
	if ((p[0] == 0xC2 || p[0] == 0xC3) && (p[1] & 0xC0) == 0x80) {
		*s += 2;
		return (p[0] & 0x03) << 6 | (p[1] & 0x3F);
	}
	do {
		*s += 1;
	} while ((*(const uint8_t *)*s & 0xC0) == 0x80);
	return '?';
}

static const struct glyph *glyph_of(const struct font *f, uint8_t ch)
{
	if (ch >= 0xA0 && f->latin1) {
		return &f->glyphs[0x5F + ch - 0xA0];
	}
	return &f->glyphs[ch >= 0x20 && ch < 0x7F ? ch - 0x20 : '?' - 0x20];
}

static int text_width(const struct font *f, const char *s)
{
	int w = 0;

	while (*s) {
		w += glyph_of(f, next_char(&s))->advance;
	}
	return w;
}

/* Left-aligned at x on baseline y, cut at max_x */
static void text_cut(struct canvas *c, const struct font *f, int x, int y, int max_x, const char *s)
{
	while (*s) {
		const struct glyph *g = glyph_of(f, next_char(&s));

		if (x + g->advance > max_x + 1) {
			return;
		}
		for (int j = 0; j < g->h; j++) {
			const uint8_t *row = f->bits + g->offset + j * ((g->w + 7) / 8);

			for (int i = 0; i < g->w; i++) {
				if (row[i / 8] & (0x80 >> (i % 8))) {
					px(c, x + g->x + i, y + g->y + j);
				}
			}
		}
		x += g->advance;
	}
}

static void text(struct canvas *c, const struct font *f, int x, int y, const char *s)
{
	text_cut(c, f, x, y, LCD_W, s);
}

static void text_mid(struct canvas *c, const struct font *f, int x, int y, const char *s)
{
	text(c, f, x - text_width(f, s) / 2, y, s);
}

static void text_right(struct canvas *c, const struct font *f, int x, int y, const char *s)
{
	text(c, f, x - text_width(f, s), y, s);
}

/* ---------------------------------------------------------------- data to text */
#define LABEL_SIZE (SCT_LABEL_LEN + 1)

static void label(const struct sct_scale *s, int i, char out[LABEL_SIZE])
{
	memcpy(out, i < s->count ? s->labels[i] : "?", i < s->count ? SCT_LABEL_LEN : 2);
	out[SCT_LABEL_LEN] = '\0';
}

/* Splits "V10" into its prefix length and number; -1 if it doesn't end in a number */
static int trailing_number(const char *s, size_t *prefix)
{
	size_t n = strlen(s), i = n;

	while (i > 0 && s[i - 1] >= '0' && s[i - 1] <= '9') {
		i--;
	}
	*prefix = i;
	return i == n ? -1 : atoi(s + i);
}

void render_half_grade(const struct sct_scale *s, uint8_t median_x2, char *out, int size)
{
	char a[LABEL_SIZE], b[LABEL_SIZE];
	size_t pa, pb;

	label(s, median_x2 / 2, a);
	if (median_x2 % 2 == 0) {
		snprintf(out, size, "%s", a);
		return;
	}
	label(s, median_x2 / 2 + 1, b);

	int na = trailing_number(a, &pa), nb = trailing_number(b, &pb);

	if (na >= 0 && nb == na + 1 && pa == pb && strncmp(a, b, pa) == 0) {
		snprintf(out, size, "%s.5", a);
	} else {
		snprintf(out, size, "%s/%s", a, b);
	}
}

static void copy_field(char *out, const char *field, size_t n)
{
	memcpy(out, field, n);
	out[n] = '\0';
}

/* The setter's grade as large as fits in `width`, baseline at y. */
static int grade_text(struct canvas *c, int y, int width, const char *s)
{
	const struct font *sizes[] = {&font_grade_l, &font_grade_m, &font_grade_s};
	const struct font *f = &font_title;

	for (int i = 0; i < 3; i++) {
		if (text_width(sizes[i], s) <= width) {
			f = sizes[i];
			break;
		}
	}
	/* keep smaller sizes in the middle of the space the large one takes */
	text_mid(c, f, LCD_W / 2, y - (font_grade_l.cap_height - f->cap_height) / 2, s);
	return text_width(f, s);
}

static void community(const struct sct_tag *t, char *out, int size)
{
	uint8_t m = sct_public_median_x2(t);

	if (m == SCT_NONE) {
		snprintf(out, size, "Community: need %u votes", (unsigned int)t->cfg.min_votes);
		return;
	}

	char g[2 * LABEL_SIZE];

	render_half_grade(&t->scale, m, g, sizeof(g));
	snprintf(out, size, "Community %s", g);
}

static void short_id(const struct sct_tag *t, char out[9])
{
	snprintf(out, 9, "TAG %04X", (unsigned int)(t->id & 0xFFFF));
}

/* ---------------------------------------------------------------- screens */
static void battery_bar(struct canvas *c, const struct render_view *v)
{
	if (!v->low_battery) {
		return;
	}
	c->white = false;
	rect(c, 0, LCD_H - 17, LCD_W, 17);
	c->white = true;
	text_mid(c, &font_bold, LCD_W / 2, LCD_H - 4, "LOW BATTERY - swap CR2450");
	c->white = false;
}

static void histogram(struct canvas *c, const struct sct_tag *t, int top, int bottom, bool labels)
{
	int first = t->route.grade - 3, last = t->route.grade + 3;

	first = first < 0 ? 0 : first;
	last = last >= t->scale.count ? t->scale.count - 1 : last;

	int n = last - first + 1, pitch = (LCD_W - 2 * MARGIN) / 7, x0 = (LCD_W - n * pitch) / 2;
	int base = labels ? bottom - 12 : bottom;
	uint32_t max = 1;

	for (int i = first; i <= last; i++) {
		max = t->bins[i] > max ? t->bins[i] : max;
	}
	for (int i = first; i <= last; i++) {
		int x = x0 + (i - first) * pitch, h = (int)((uint64_t)t->bins[i] * (base - top - 2) / max);
		char s[LABEL_SIZE];

		h = t->bins[i] && h < 2 ? 2 : h;
		rect(c, x + 2, base - h, pitch - 4, h);
		rect(c, x + 2, base, pitch - 4, 1);
		if (i == t->route.grade) { /* the setter's grade: dashed marker over the bar */
			for (int y = top - 2; y < base - h - 1; y += 4) {
				rect(c, x + pitch / 2, y, 1, 2);
			}
		}
		if (labels) {
			label(&t->scale, i, s);
			if (text_width(&font_text, s) <= pitch) {
				text_mid(c, i == t->route.grade ? &font_bold : &font_text, x + pitch / 2, bottom,
					 s);
			}
		}
	}
}

static void draw_live(struct canvas *c, const struct sct_tag *t, const struct render_view *v)
{
	const struct sct_route *r = &t->route;
	char colour[13], zone[13], ini[5], s[40], g[LABEL_SIZE];
	int right;

	copy_field(colour, r->colour, 12);
	copy_field(zone, r->zone, 12);
	copy_field(ini, r->initials, 4);

	snprintf(s, sizeof(s), "%s%s%02u/%02u", ini, ini[0] ? " " : "",
		 (unsigned int)(r->flags & SCT_ROUTE_DAY_FIRST ? r->day : r->month) % 100U,
		 (unsigned int)(r->flags & SCT_ROUTE_DAY_FIRST ? r->month : r->day) % 100U);
	text_right(c, &font_text, LCD_W - MARGIN, 16, s);
	right = LCD_W - MARGIN - text_width(&font_text, s) - 6;
	snprintf(s, sizeof(s), "%s%s%s", colour, colour[0] && zone[0] ? " \xC2\xB7 " : "", zone);
	text_cut(c, &font_bold, MARGIN, 16, right, s);

	label(&t->scale, r->grade, g);
	int w = grade_text(c, 99, LCD_W - 2 * MARGIN, g);

	if (w <= LCD_W - 2 * 24) { /* what the side buttons do, if there is room beside the grade */
		arrow_v(c, 9, 63, 6, 1);
		arrow_v(c, LCD_W - 10, 63, 6, -1);
	}
	text_mid(c, &font_text, LCD_W / 2, 113, "setter grade");
	rect(c, MARGIN, 119, LCD_W - 2 * MARGIN, 1);

	uint32_t total = sct_votes_total(t->bins);

	if (sct_public_median_x2(t) == SCT_NONE) {
		s[0] = '\0'; /* "need 5 votes" takes the whole line */
	} else if (total < 100) {
		snprintf(s, sizeof(s), total == 1 ? "%u vote" : "%u votes", (unsigned int)total);
	} else {
		snprintf(s, sizeof(s), "%u", (unsigned int)total);
	}
	text_right(c, &font_text, LCD_W - MARGIN, 133, s);
	right = LCD_W - MARGIN - text_width(&font_text, s) - 4;
	community(t, s, sizeof(s));
	text_cut(c, &font_bold, MARGIN, 133, right, s);
	histogram(c, t, 142, v->low_battery ? 181 : 197, !v->low_battery);
	battery_bar(c, v);
}

static void draw_voting(struct canvas *c, const struct ui *ui)
{
	const struct sct_tag *t = ui->tag;
	char g[2 * LABEL_SIZE], s[64];

	text_mid(c, &font_title, LCD_W / 2, 20, "YOUR GRADE?");
	label(&t->scale, ui->vote_grade, g);
	if (grade_text(c, 118, LCD_W - 2 * 26, g) <= LCD_W - 2 * 26) {
		arrow_v(c, 12, 82, 9, 1);
		arrow_v(c, LCD_W - 13, 82, 9, -1);
	}
	label(&t->scale, t->route.grade, g);
	snprintf(s, sizeof(s), "setter %s", g);
	if (sct_public_median_x2(t) != SCT_NONE) {
		render_half_grade(&t->scale, sct_public_median_x2(t), g, sizeof(g));
		snprintf(s + strlen(s), sizeof(s) - strlen(s), " \xC2\xB7 community %s", g);
	}
	text_mid(c, &font_text, LCD_W / 2, 146, s);
	rect(c, 30, 170, 140, 24);
	c->white = true;
	check_mark(c, 58, 182, 6, 2);
	text(c, &font_title, 74, 187, "SUBMIT");
	c->white = false;
}

static void draw_message(struct canvas *c, const char *title, const char *l1, const char *l2)
{
	text_mid(c, &font_title, LCD_W / 2, 84, title);
	text_mid(c, &font_bold, LCD_W / 2, 112, l1);
	text_mid(c, &font_bold, LCD_W / 2, 130, l2);
}

static void draw_thanks(struct canvas *c, const struct sct_tag *t)
{
	char s[64];
	uint32_t n = sct_votes_total(t->bins);

	for (int y = -34; y <= 34; y++) { /* ring */
		for (int x = -34; x <= 34; x++) {
			int d = x * x + y * y;

			if (d <= 34 * 34 && d >= 30 * 30) {
				px(c, 100 + x, 62 + y);
			}
		}
	}
	check_mark(c, 100, 62, 16, 5);
	text_mid(c, &font_title, LCD_W / 2, 128, "Thanks!");
	community(t, s, sizeof(s));
	text_mid(c, &font_bold, LCD_W / 2, 152, s);
	snprintf(s, sizeof(s), n == 1 ? "%u vote" : "%u votes", (unsigned int)n);
	text_mid(c, &font_text, LCD_W / 2, 168, s);
}

static void draw_qr(struct canvas *c, const struct ui *ui, const struct render_view *v)
{
	enum { VERSION = 3, SCALE = 5 };
	static uint8_t qr[qrcodegen_BUFFER_LEN_FOR_VERSION(VERSION)], tmp[sizeof(qr)];
	char s[SCT_QR_TEXT_LEN + 1];
	int64_t left = ui->deadline - v->now;

	text_mid(c, &font_bold, LCD_W / 2, 14, "SCAN WITH SETTER APP");
	sct_qr_text(ui->tag, s);
	if (qrcodegen_encodeText(s, tmp, qr, qrcodegen_Ecc_MEDIUM, VERSION, VERSION, qrcodegen_Mask_0, false)) {
		int n = qrcodegen_getSize(qr), x0 = (LCD_W - n * SCALE) / 2, y0 = 24;

		for (int y = 0; y < n; y++) {
			for (int x = 0; x < n; x++) {
				if (qrcodegen_getModule(qr, x, y)) {
					rect(c, x0 + x * SCALE, y0 + y * SCALE, SCALE, SCALE);
				}
			}
		}
	}
	short_id(ui->tag, s);
	text_mid(c, &font_bold, LCD_W / 2, 184, s);
	left = left < 0 ? 0 : left > UI_QR_MS ? UI_QR_MS : left;
	frame(c, 30, 190, 140, 6, 1);
	rect(c, 30, 190, (int)(140 * left / UI_QR_MS), 6);
}

static void draw_level(struct canvas *c, const struct render_view *v)
{
	char s[24];
	int t = v->tilt;

	text_mid(c, &font_title, LCD_W / 2, 20, "LEVEL THE BASE");
	if (t == SCT_TILT_NONE) {
		draw_message(c, "Too flat to level", "This wall is too close to", "horizontal to measure");
		return;
	}

	int mag = abs(t);

	snprintf(s, sizeof(s), "%s%d.%d\xC2\xB0", t < 0 ? "-" : t > 0 ? "+" : "", mag / 10, mag % 10);
	text_mid(c, &font_grade_s, LCD_W / 2, 74, s);

	/* bubble: 10 degrees to each end */
	int x = 100 + (t > 100 ? 100 : t < -100 ? -100 : t) * 74 / 100;

	frame(c, 16, 92, 168, 22, 2);
	rect(c, 100 - 10, 92, 1, 22);
	rect(c, 100 + 10, 92, 1, 22);
	rect(c, x - 7, 96, 15, 14);
	if (mag <= 10) {
		check_mark(c, 58, 146, 8, 3);
		text(c, &font_title, 76, 152, "LEVEL");
		text_mid(c, &font_text, LCD_W / 2, 172, "Tighten the screw, check again");
	} else {
		text_mid(c, &font_title, LCD_W / 2, 142, "Turn the base");
		text_mid(c, &font_title, LCD_W / 2, 162, t > 0 ? "< anticlockwise" : "clockwise >");
	}
	text_mid(c, &font_text, LCD_W / 2, 194, "any button: done");
}

void render_screen(uint8_t fb[LCD_BYTES], const struct ui *ui, const struct render_view *v)
{
	struct canvas c = {.fb = fb};
	const struct sct_tag *t = ui->tag;
	char s[40];

	memset(fb, 0, LCD_BYTES);
	switch (ui->screen) {
	case UI_LIVE:
		draw_live(&c, t, v);
		break;
	case UI_VOTING:
		draw_voting(&c, ui);
		break;
	case UI_THANKS:
		draw_thanks(&c, t);
		break;
	case UI_COOLDOWN:
		snprintf(s, sizeof(s), "in %d seconds", ui_cooldown_left(ui, v->now));
		draw_message(&c, "VOTE SAVED", "Next vote on this tag", s);
		break;
	case UI_BUSY:
		draw_message(&c, "LOTS OF VOTES", "This tag has had enough", "votes for this hour");
		break;
	case UI_QR:
		draw_qr(&c, ui, v);
		break;
	case UI_LEVEL:
		draw_level(&c, v);
		break;
	case UI_RESET_ASK:
		draw_message(&c, "ERASE THIS TAG?", "Take the battery out now", "to erase. Any button: no");
		break;
	case UI_IDLE:
		draw_message(&c, "NEW PROBLEM", "coming soon", "");
		battery_bar(&c, v);
		break;
	case UI_UNCLAIMED:
		short_id(t, s);
		text_mid(&c, &font_grade_s, LCD_W / 2, 70, "NEW TAG");
		draw_message(&c, "", "Hold the top or bottom", "button to add it to the app");
		text_mid(&c, &font_bold, LCD_W / 2, 170, s);
		battery_bar(&c, v);
		break;
	case UI_OFF:
		short_id(t, s);
		text_mid(&c, &font_grade_m, LCD_W / 2, 90, "OFF");
		text_mid(&c, &font_bold, LCD_W / 2, 122, "Hold any button for 2 s");
		snprintf(s + strlen(s), sizeof(s) - strlen(s), " \xC2\xB7 battery %u%%", (unsigned int)v->battery);
		text_mid(&c, &font_text, LCD_W / 2, 150, s);
		break;
	}
}

void render_test_pattern(uint8_t fb[LCD_BYTES])
{
	struct canvas c = {.fb = fb};

	memset(fb, 0, LCD_BYTES);
	frame(&c, 0, 0, LCD_W, LCD_H, 1);
	arrow_v(&c, 100, 24, 16, -1);
	text_mid(&c, &font_title, 100, 54, "UP");
	text(&c, &font_title, 8, 20, "TL");
	text_right(&c, &font_title, 192, 20, "TR");
	text(&c, &font_title, 8, 192, "BL");
	text_right(&c, &font_title, 192, 192, "BR");
	for (int y = 0; y < 48; y++) { /* checkerboards of 1, 2 and 4 px */
		for (int x = 0; x < 48; x++) {
			if ((x + y) & 1) {
				px(&c, 20 + x, 70 + y);
			}
			if ((x / 2 + y / 2) & 1) {
				px(&c, 76 + x, 70 + y);
			}
			if ((x / 4 + y / 4) & 1) {
				px(&c, 132 + x, 70 + y);
			}
		}
	}
	rect(&c, 20, 130, 160, 30);
	c.white = true;
	text_mid(&c, &font_title, 100, 150, "SCT TEST");
}

void render_to_panel(const uint8_t fb[LCD_BYTES], uint8_t panel[LCD_BYTES], uint8_t rotation, uint8_t panel_quarter,
		     bool panel_mirror)
{
	/* With edge E up the tag has been turned a quarter anticlockwise, so the picture turns clockwise. */
	int q = (rotation + panel_quarter) & 3;

	memset(panel, 0xFF, LCD_BYTES);
	for (int y = 0; y < LCD_H; y++) {
		for (int x = 0; x < LCD_W; x++) {
			if (!(fb[y * LCD_STRIDE + x / 8] & (0x80 >> (x % 8)))) {
				continue;
			}

			int u = x, w = y;

			for (int i = 0; i < q; i++) { /* one clockwise quarter turn */
				int t = u;

				u = LCD_W - 1 - w;
				w = t;
			}
			if (panel_mirror) {
				u = LCD_W - 1 - u;
			}
			panel[w * LCD_STRIDE + u / 8] &= ~(0x80 >> (u % 8));
		}
	}
}
