#include "buttons.h"

#include "orient.h"

static enum btn_event hold_event(uint8_t roles, int *ms)
{
	switch (roles) {
	case SCT_ROLE_OK:
		*ms = BTN_HOLD_QR_MS;
		return BTN_HOLD_QR;
	case SCT_ROLE_DOWN | SCT_ROLE_UP:
		*ms = BTN_HOLD_LEVEL_MS;
		return BTN_HOLD_LEVEL;
	case SCT_ROLE_OK | SCT_ROLE_DOWN:
		*ms = BTN_HOLD_SHIP_MS;
		return BTN_HOLD_SHIP;
	case SCT_ROLE_OK | SCT_ROLE_UP:
		*ms = BTN_HOLD_RESET_MS;
		return BTN_HOLD_RESET;
	default:
		return BTN_NONE;
	}
}

int64_t btn_deadline(const struct buttons *b)
{
	int ms;

	/* A hold only counts with everything of this press still down */
	if (b->used || b->roles == 0 || b->roles != b->peak || hold_event(b->roles, &ms) == BTN_NONE) {
		return INT64_MAX;
	}
	return b->since + ms;
}

enum btn_event btn_update(struct buttons *b, uint8_t roles, int64_t now)
{
	enum btn_event ev = BTN_NONE;
	int ms;

	/* The hold that was running may have finished before this change */
	if (now >= btn_deadline(b)) {
		b->used = true;
		ev = hold_event(b->roles, &ms);
	}
	if (roles == b->roles) {
		return ev;
	}
	if (roles == 0) {
		if (!b->used) {
			switch (b->peak) {
			case SCT_ROLE_DOWN:
				ev = BTN_TAP_DOWN;
				break;
			case SCT_ROLE_UP:
				ev = BTN_TAP_UP;
				break;
			case SCT_ROLE_OK:
				ev = BTN_TAP_OK;
				break;
			default: /* a chord let go early */
				break;
			}
		}
		b->peak = 0;
		b->used = false;
	} else if (b->roles == 0) { /* a new press */
		b->peak = 0;
		b->used = false;
		b->since = now;
	} else if (roles & ~b->roles) {
		b->since = now;
	}
	b->roles = roles;
	b->peak |= roles;
	return ev;
}
