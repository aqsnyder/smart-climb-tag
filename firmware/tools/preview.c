/*
 * Draws every tag screen on a PC, with the firmware's own renderer. Build and run with tools/preview.sh.
 * Writes one PBM per screen into the folder given.
 */
#include <stdio.h>
#include <string.h>

#include "orient.h"
#include "render.h"

static struct sct_tag tag;
static struct ui ui;
static struct render_view view = {.battery = 87, .tilt = SCT_TILT_NONE};
static const char *dir;

static void save(const char *name, const uint8_t *fb)
{
	char path[300];

	snprintf(path, sizeof(path), "%s/%s.pbm", dir, name);
	FILE *f = fopen(path, "wb");

	if (!f) {
		perror(path);
		return;
	}
	fprintf(f, "P4\n%d %d\n", LCD_W, LCD_H);
	fwrite(fb, 1, LCD_BYTES, f);
	fclose(f);
}

static void shot(const char *name, enum ui_screen s)
{
	uint8_t fb[LCD_BYTES];

	ui.screen = s;
	render_screen(fb, &ui, &view);
	save(name, fb);
}

static void labels(const char *const *l, int n)
{
	memset(&tag.scale, 0, sizeof(tag.scale));
	tag.scale.id = 1;
	tag.scale.count = n;
	for (int i = 0; i < n; i++) {
		memcpy(tag.scale.labels[i], l[i], strlen(l[i]));
	}
}

int main(int argc, char **argv)
{
	static const char *const v[] = {"VB", "V0", "V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10"};
	static const char *const font[] = {"4", "5", "5+", "6A", "6A+", "6B", "6B+", "6C", "6C+", "7A"};
	static const char *const circuit[] = {"Yellow", "Green", "Blue", "Red", "Black"};
	uint8_t fb[LCD_BYTES];

	dir = argc > 1 ? argv[1] : ".";
	sct_tag_init(&tag, 0x12AB3F9A);
	ui_init(&ui, &tag, 0);
	shot("01-unclaimed", UI_UNCLAIMED);
	tag.claimed = true;
	labels(v, 12);
	shot("02-idle", UI_IDLE);
	tag.route = (struct sct_route){.id = 1, .scale_id = 1, .grade = 5, .colour = "ORANGE", .zone = "CAVE",
				       .initials = "JR", .year = 26, .month = 12, .day = 8};
	tag.bins[5] = 2;
	shot("03-live-few-votes", UI_LIVE);
	memcpy(tag.bins, (uint16_t[SCT_BINS]){0, 0, 0, 1, 4, 6, 9, 2, 1}, sizeof(tag.bins));
	shot("04-live", UI_LIVE);
	ui.vote_grade = 6;
	shot("05-voting", UI_VOTING);
	shot("06-thanks", UI_THANKS);
	ui.cooldown_until = 8000;
	shot("07-cooldown", UI_COOLDOWN);
	for (int i = 0; i < SCT_KEY_LEN; i++) {
		tag.qr_secret[i] = 0xA0 + i;
	}
	ui.deadline = 40000;
	shot("08-pairing", UI_QR);
	view.tilt = 35;
	shot("09-level-off", UI_LEVEL);
	view.tilt = -4;
	shot("10-level-ok", UI_LEVEL);
	view.tilt = SCT_TILT_NONE;
	shot("11-level-flat", UI_LEVEL);
	shot("12-reset-ask", UI_RESET_ASK);
	shot("13-off", UI_OFF);
	view.low_battery = true;
	tag.route.grade = 11;
	memcpy(tag.route.zone, "SLAB LEFT 12", 12);
	memset(tag.bins, 0, sizeof(tag.bins));
	tag.bins[10] = 61;
	tag.bins[11] = 60;
	shot("14-live-v10-low-battery", UI_LIVE);
	view.low_battery = false;
	labels(font, 10);
	tag.route.grade = 4;
	memcpy(tag.bins, (uint16_t[SCT_BINS]){0, 0, 1, 5, 5, 0}, sizeof(tag.bins));
	shot("15-live-font", UI_LIVE);
	labels(circuit, 5);
	tag.route.grade = 0;
	memcpy(tag.route.colour, "T\xC3\x9CRKIS\0\0\0\0", 12);
	memcpy(tag.bins, (uint16_t[SCT_BINS]){7, 3}, sizeof(tag.bins));
	shot("16-live-circuit", UI_LIVE);
	render_test_pattern(fb);
	save("17-test-pattern", fb);
	return 0;
}
