#include "tag.h"

#include <stdio.h>
#include <string.h>

_Static_assert(sizeof(struct sct_route) == 36, "Route is 36 bytes on the wire");
_Static_assert(sizeof(struct sct_scale) == 162, "Scale is 162 bytes on the wire");
_Static_assert(sizeof(struct sct_config) == 8, "SET_CONFIG has 8 argument bytes");
_Static_assert(sizeof(struct sct_votes_wire) == 40, "Votes is 40 bytes on the wire");
_Static_assert(sizeof(struct sct_info_wire) == 20, "Info is 20 bytes on the wire");
_Static_assert(sizeof(struct sct_advert_wire) == 18, "The advert is 18 bytes");

static const struct sct_config default_config = {
	.cooldown_s = 10, .hourly_cap = 120, .min_votes = 5, .open_min = 0, .close_min = 0};

void sct_tag_factory_reset(struct sct_tag *t)
{
	uint32_t id = t->id;

	memset(t, 0, sizeof(*t));
	t->id = id;
	t->cfg = default_config;
}

void sct_tag_init(struct sct_tag *t, uint32_t id)
{
	t->id = id;
	sct_tag_factory_reset(t);
}

/* ---------------------------------------------------------------- validation */
bool sct_scale_valid(const struct sct_scale *s)
{
	if (s->id == SCT_NONE || s->count < 1 || s->count > SCT_BINS) {
		return false;
	}
	for (int i = 0; i < s->count; i++) {
		if (s->labels[i][0] == '\0') {
			return false;
		}
	}
	return true;
}

bool sct_route_valid(const struct sct_route *r, const struct sct_scale *s)
{
	return r->id != 0 && r->scale_id == s->id && r->grade < s->count && r->month >= 1 && r->month <= 12 &&
	       r->day >= 1 && r->day <= 31;
}

bool sct_config_valid(const struct sct_config *c)
{
	return c->hourly_cap > 0 && c->min_votes > 0 && c->open_min < 1440 && c->close_min < 1440;
}

/* ---------------------------------------------------------------- signing */
static bool signature_ok(const struct sct_tag *t, const uint8_t key[SCT_KEY_LEN], uint8_t target,
			 const uint8_t *payload, size_t len, const uint8_t *sig)
{
	uint8_t mac[32];
	uint8_t bound[5] = {t->id, t->id >> 8, t->id >> 16, t->id >> 24, target};
	const struct sct_buf parts[] = {
		{"sct1", 4}, {t->challenge, SCT_CHALLENGE_LEN}, {bound, sizeof(bound)}, {payload, len}};
	uint8_t diff = 0;

	if (sct_hmac_sha256(key, parts, 4, mac) != 0) {
		return false;
	}
	for (int i = 0; i < SCT_SIG_LEN; i++) { /* constant time */
		diff |= mac[i] ^ sig[i];
	}
	return diff == 0;
}

static bool unwrap_key(const uint8_t wrapping[SCT_KEY_LEN], const char *label, const uint8_t *challenge,
		       const uint8_t *wrapped, uint8_t out[SCT_KEY_LEN])
{
	uint8_t pad[32];
	const struct sct_buf parts[] = {{label, strlen(label)}, {challenge, SCT_CHALLENGE_LEN}};

	if (sct_hmac_sha256(wrapping, parts, 2, pad) != 0) {
		return false;
	}
	for (int i = 0; i < SCT_KEY_LEN; i++) {
		out[i] = wrapped[i] ^ pad[i];
	}
	return true;
}

uint16_t sct_gym_hash(const struct sct_tag *t)
{
	uint8_t mac[32];
	const struct sct_buf part = {"gym-id", 6};

	if (!t->claimed || sct_hmac_sha256(t->key, &part, 1, mac) != 0) {
		return 0;
	}
	return mac[0] | (mac[1] << 8);
}

/* ---------------------------------------------------------------- writes */
static enum sct_err write_route(struct sct_tag *t, const uint8_t *p, struct sct_effect *fx)
{
	struct sct_route r;

	memcpy(&r, p, sizeof(r));
	if (!sct_scale_valid(&t->scale) || !sct_route_valid(&r, &t->scale)) {
		return SCT_ERR_BAD_VALUE;
	}
	if (r.id != t->route.id) {
		memset(t->bins, 0, sizeof(t->bins));
		fx->fx |= SCT_FX_SAVE_VOTES;
	}
	t->route = r;
	fx->fx |= SCT_FX_SAVE_ROUTE | SCT_FX_REDRAW;
	return SCT_OK;
}

static enum sct_err write_scale(struct sct_tag *t, const uint8_t *p, struct sct_effect *fx)
{
	struct sct_scale s;

	memcpy(&s, p, sizeof(s));
	if (!sct_scale_valid(&s)) {
		return SCT_ERR_BAD_VALUE;
	}
	if (t->route.id != 0) {
		/* A live route's votes are indexes into the scale: only a label fix is safe. */
		if (s.id != t->scale.id || s.count <= t->route.grade) {
			return SCT_ERR_WRONG_STATE;
		}
		for (int i = s.count; i < SCT_BINS; i++) {
			if (t->bins[i] != 0) {
				return SCT_ERR_WRONG_STATE;
			}
		}
	}
	if (memcmp(&s, &t->scale, sizeof(s)) == 0) {
		return SCT_OK; /* nothing to store or draw */
	}
	t->scale = s;
	fx->fx |= SCT_FX_SAVE_SCALE | SCT_FX_REDRAW;
	return SCT_OK;
}

/* Argument bytes after the opcode, or -1 for an unknown opcode */
static int command_args(uint8_t op)
{
	switch (op) {
	case SCT_OP_IDENTIFY:
	case SCT_OP_FACTORY_RESET:
	case SCT_OP_DFU_ENABLE:
	case SCT_OP_SHIP_MODE:
	case SCT_OP_LEVEL_BASE:
		return 0;
	case SCT_OP_RETIRE:
	case SCT_OP_CLEAR_VOTES:
		return 2;
	case SCT_OP_SET_TIME:
		return 6;
	case SCT_OP_SET_CONFIG:
		return sizeof(struct sct_config);
	case SCT_OP_CLAIM:
	case SCT_OP_REKEY:
		return SCT_KEY_LEN;
	default:
		return -1;
	}
}

static enum sct_err run_command(struct sct_tag *t, uint8_t op, const uint8_t *a, struct sct_effect *fx)
{
	uint8_t key[SCT_KEY_LEN];
	struct sct_config cfg;

	switch (op) {
	case SCT_OP_IDENTIFY:
		fx->fx |= SCT_FX_IDENTIFY;
		return SCT_OK;
	case SCT_OP_RETIRE:
	case SCT_OP_CLEAR_VOTES:
		if (t->route.id == 0) {
			return SCT_ERR_WRONG_STATE;
		}
		if ((a[0] | (a[1] << 8)) != t->route.id) {
			return SCT_ERR_ROUTE_MISMATCH;
		}
		if (op == SCT_OP_RETIRE) {
			memset(&t->route, 0, sizeof(t->route));
			fx->fx |= SCT_FX_SAVE_ROUTE;
		}
		memset(t->bins, 0, sizeof(t->bins));
		fx->fx |= SCT_FX_SAVE_VOTES | SCT_FX_REDRAW;
		return SCT_OK;
	case SCT_OP_SET_TIME: {
		int16_t tz = (int16_t)(a[4] | (a[5] << 8));

		if (tz < -14 * 60 || tz > 14 * 60) {
			return SCT_ERR_BAD_VALUE;
		}
		fx->unix_utc = a[0] | (a[1] << 8) | (a[2] << 16) | ((uint32_t)a[3] << 24);
		fx->tz_offset_min = tz;
		fx->fx |= SCT_FX_TIME;
		return SCT_OK;
	}
	case SCT_OP_SET_CONFIG:
		memcpy(&cfg, a, sizeof(cfg));
		if (!sct_config_valid(&cfg)) {
			return SCT_ERR_BAD_VALUE;
		}
		if (memcmp(&cfg, &t->cfg, sizeof(cfg)) == 0) {
			return SCT_OK; /* the app sends it on every visit */
		}
		t->cfg = cfg;
		fx->fx |= SCT_FX_SAVE_CFG | SCT_FX_REDRAW;
		return SCT_OK;
	case SCT_OP_CLAIM:
		if (!unwrap_key(t->qr_secret, "claim", t->challenge, a, key)) {
			return SCT_ERR_BAD_SIGNATURE;
		}
		memcpy(t->key, key, sizeof(key));
		t->claimed = true;
		t->qr_active = false;
		memset(t->qr_secret, 0, sizeof(t->qr_secret));
		fx->fx |= SCT_FX_SAVE_KEY | SCT_FX_REDRAW;
		return SCT_OK;
	case SCT_OP_REKEY:
		if (!unwrap_key(t->key, "rekey", t->challenge, a, key)) {
			return SCT_ERR_BAD_SIGNATURE;
		}
		memcpy(t->key, key, sizeof(key));
		fx->fx |= SCT_FX_SAVE_KEY;
		return SCT_OK;
	case SCT_OP_FACTORY_RESET:
		sct_tag_factory_reset(t);
		fx->fx |= SCT_FX_RESET | SCT_FX_REDRAW;
		return SCT_OK;
	case SCT_OP_DFU_ENABLE:
		fx->fx |= SCT_FX_DFU;
		return SCT_OK;
	case SCT_OP_SHIP_MODE:
		fx->fx |= SCT_FX_SHIP;
		return SCT_OK;
	case SCT_OP_LEVEL_BASE:
		fx->fx |= SCT_FX_LEVEL;
		return SCT_OK;
	default:
		return SCT_ERR_UNKNOWN_OPCODE;
	}
}

enum sct_err sct_tag_write(struct sct_tag *t, uint8_t target, const uint8_t *buf, size_t len,
			   struct sct_effect *fx)
{
	const uint8_t *key = t->key;
	size_t payload;

	memset(fx, 0, sizeof(*fx));

	switch (target) {
	case SCT_TARGET_ROUTE:
		payload = sizeof(struct sct_route);
		break;
	case SCT_TARGET_SCALE:
		payload = sizeof(struct sct_scale);
		break;
	default:
		if (len < 1) {
			return SCT_ERR_BAD_LENGTH;
		}
		if (command_args(buf[0]) < 0) {
			return SCT_ERR_UNKNOWN_OPCODE;
		}
		payload = 1 + command_args(buf[0]);
		target = buf[0];
		break;
	}
	if (len != payload + SCT_SIG_LEN) {
		return SCT_ERR_BAD_LENGTH;
	}
	if (target == SCT_OP_CLAIM) {
		if (t->claimed) {
			return SCT_ERR_WRONG_STATE;
		}
		if (!t->qr_active) {
			return SCT_ERR_NOT_PAIRING;
		}
		key = t->qr_secret;
	} else if (!t->claimed) {
		return SCT_ERR_WRONG_STATE;
	}
	if (!signature_ok(t, key, target, buf, payload, buf + payload)) {
		return SCT_ERR_BAD_SIGNATURE;
	}

	switch (target) {
	case SCT_TARGET_ROUTE:
		return write_route(t, buf, fx);
	case SCT_TARGET_SCALE:
		return write_scale(t, buf, fx);
	default:
		return run_command(t, target, buf + 1, fx);
	}
}

/* ---------------------------------------------------------------- votes */
uint32_t sct_votes_total(const uint16_t bins[SCT_BINS])
{
	uint32_t n = 0;

	for (int i = 0; i < SCT_BINS; i++) {
		n += bins[i];
	}
	return n;
}

static uint8_t nth_vote(const uint16_t bins[SCT_BINS], uint32_t k)
{
	for (int i = 0; i < SCT_BINS; i++) {
		if (k < bins[i]) {
			return i;
		}
		k -= bins[i];
	}
	return SCT_BINS - 1;
}

uint8_t sct_votes_median_x2(const uint16_t bins[SCT_BINS])
{
	uint32_t n = sct_votes_total(bins);

	return n == 0 ? SCT_NONE : nth_vote(bins, (n - 1) / 2) + nth_vote(bins, n / 2);
}

void sct_vote_add(struct sct_tag *t, uint8_t grade)
{
	if (grade < SCT_BINS && t->bins[grade] < UINT16_MAX) {
		t->bins[grade]++;
	}
}

uint8_t sct_public_median_x2(const struct sct_tag *t)
{
	if (!sct_has_route(t) || sct_votes_total(t->bins) < t->cfg.min_votes) {
		return SCT_NONE;
	}
	return sct_votes_median_x2(t->bins);
}

bool sct_drift(const struct sct_tag *t)
{
	uint8_t m = sct_public_median_x2(t);
	int d = (int)m - 2 * t->route.grade;

	return m != SCT_NONE && (d >= 2 || d <= -2);
}

/* ---------------------------------------------------------------- encoders */
static uint16_t total16(const struct sct_tag *t)
{
	uint32_t n = sct_votes_total(t->bins);

	return n > UINT16_MAX ? UINT16_MAX : n;
}

void sct_votes_encode(const struct sct_tag *t, struct sct_votes_wire *w)
{
	memset(w, 0, sizeof(*w));
	w->route_id = t->route.id;
	w->scale_id = t->route.id ? t->route.scale_id : SCT_NONE;
	w->grade = t->route.id ? t->route.grade : SCT_NONE;
	w->total = total16(t);
	w->median_x2 = sct_votes_median_x2(t->bins);
	memcpy(w->bins, t->bins, sizeof(w->bins));
}

uint8_t sct_flags(const struct sct_tag *t, uint8_t extra_flags)
{
	return extra_flags | (sct_drift(t) ? SCT_FLAG_DRIFT : 0) | (t->claimed ? 0 : SCT_FLAG_UNCLAIMED);
}

void sct_advert_encode(const struct sct_tag *t, uint16_t gym_hash, uint8_t battery, uint8_t extra_flags,
		       struct sct_advert_wire *w)
{
	bool route = sct_has_route(t);

	*w = (struct sct_advert_wire){
		.company = SCT_COMPANY_ID,
		.version = SCT_PROTO_VERSION,
		.tag_id = t->id,
		.gym_hash = gym_hash,
		.route_id = route ? t->route.id : 0,
		.scale_id = route ? t->route.scale_id : SCT_NONE,
		.grade = route ? t->route.grade : SCT_NONE,
		.median_x2 = sct_public_median_x2(t),
		.votes = route ? total16(t) : 0,
		.battery = battery,
		.flags = sct_flags(t, extra_flags),
	};
}

void sct_qr_text(const struct sct_tag *t, char out[SCT_QR_TEXT_LEN + 1])
{
	int n = snprintf(out, SCT_QR_TEXT_LEN + 1, "SCT:1/%08X/", (unsigned int)t->id);

	for (int i = 0; i < SCT_KEY_LEN; i++) {
		n += snprintf(out + n, SCT_QR_TEXT_LEN + 1 - n, "%02X", t->qr_secret[i]);
	}
}
