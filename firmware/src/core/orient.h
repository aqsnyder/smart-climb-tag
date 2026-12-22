/* Which way up is the tag, and how far off square is the base (docs/tag-ui.md, Orientation and Install mode). */
#pragma once

#include <stdbool.h>
#include <stdint.h>

/* Edges and buttons in the front view, clockwise. A rotation is the edge that points up. */
enum sct_edge { SCT_EDGE_N, SCT_EDGE_E, SCT_EDGE_S, SCT_EDGE_W };

/* Below this in-plane gravity the wall is too flat to tell (guess, tune on the prototype) */
#define ORIENT_MIN_MG        300
/* Turn the screen only when the tag is this many degrees past the 45 degree corner (guess) */
#define ORIENT_HYSTERESIS_DEG 10

/*
 * How the accelerometer sits in the tag: its (x, y) maps to the front view (x right, y up) by an optional mirror of
 * x, then `quarter` counterclockwise quarter turns.
 */
struct orient_mount {
	uint8_t quarter;
	uint8_t mirror;
};
void orient_map(const struct orient_mount *m, int ax, int ay, int *x, int *y);
/*
 * Work out the mount from two readings: `n` with the N edge up, `e` with the E edge up. False if they don't fit a
 * sensor mounted square to the board.
 */
bool orient_solve_mount(const int n[2], const int e[2], struct orient_mount *out);

/* x, y in mg, front view, reading +1 g along the edge that is up. Returns the new rotation, or `current`. */
uint8_t orient_rotation(int x, int y, uint8_t current);
/*
 * Tenths of a degree the tag is turned clockwise from square at the nearest detent (-450..450), so positive means
 * turn the base anticlockwise. SCT_TILT_NONE (0x7FFF) if too flat.
 */
int16_t orient_tilt(int x, int y);

/* Button roles by position on the screen */
enum sct_role { SCT_ROLE_DOWN = 1, SCT_ROLE_UP = 2, SCT_ROLE_OK = 4 };
/* `pressed`: bit n = the button at edge n. Returns a mask of roles. */
uint8_t orient_roles(uint8_t pressed, uint8_t rotation);
