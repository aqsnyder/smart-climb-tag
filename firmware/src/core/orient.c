#include "orient.h"

#include <math.h>
#include <stdlib.h>

#include "tag.h"

#define DEG_PER_RAD 57.29578f

void orient_map(const struct orient_mount *m, int ax, int ay, int *x, int *y)
{
	int px = m->mirror ? -ax : ax, py = ay;

	for (int i = 0; i < (m->quarter & 3); i++) {
		int t = px;

		px = -py;
		py = t;
	}
	*x = px;
	*y = py;
}

bool orient_solve_mount(const int n[2], const int e[2], struct orient_mount *out)
{
	for (uint8_t k = 0; k < 8; k++) {
		struct orient_mount m = {.quarter = k & 3, .mirror = k >> 2};
		int nx, ny, ex, ey;

		orient_map(&m, n[0], n[1], &nx, &ny);
		orient_map(&m, e[0], e[1], &ex, &ey);
		/* N up reads along +y, E up reads along +x, each within 30 degrees or so */
		if (ny > ORIENT_MIN_MG && ny > 2 * abs(nx) && ex > ORIENT_MIN_MG && ex > 2 * abs(ey)) {
			*out = m;
			return true;
		}
	}
	return false;
}

static bool too_flat(int x, int y)
{
	return x * x + y * y < ORIENT_MIN_MG * ORIENT_MIN_MG;
}

/* Degrees clockwise from the N edge to "up", 0..360 */
static float up_angle(int x, int y)
{
	float a = atan2f((float)x, (float)y) * DEG_PER_RAD;

	return a < 0 ? a + 360.0f : a;
}

uint8_t orient_rotation(int x, int y, uint8_t current)
{
	if (too_flat(x, y)) {
		return current;
	}

	float off = up_angle(x, y) - 90.0f * (current & 3);

	if (off > 180.0f) {
		off -= 360.0f;
	} else if (off < -180.0f) {
		off += 360.0f;
	}
	if (fabsf(off) <= 45.0f + ORIENT_HYSTERESIS_DEG) {
		return current;
	}
	return (uint8_t)lroundf(up_angle(x, y) / 90.0f) & 3;
}

int16_t orient_tilt(int x, int y)
{
	if (too_flat(x, y)) {
		return SCT_TILT_NONE;
	}

	float a = up_angle(x, y);
	float rest = a - 90.0f * roundf(a / 90.0f);

	/* "Up" sits clockwise of the edge when the tag itself is turned anticlockwise, hence the sign. */
	return (int16_t)lroundf(-rest * 10.0f);
}

uint8_t orient_roles(uint8_t pressed, uint8_t rotation)
{
	uint8_t roles = 0;

	for (uint8_t edge = 0; edge < 4; edge++) {
		if (!(pressed & (1 << edge))) {
			continue;
		}
		switch ((edge - rotation) & 3) { /* position on the screen, clockwise from the top */
		case 1:
			roles |= SCT_ROLE_UP;
			break;
		case 3:
			roles |= SCT_ROLE_DOWN;
			break;
		default:
			roles |= SCT_ROLE_OK;
			break;
		}
	}
	return roles;
}
