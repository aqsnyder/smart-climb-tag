/*
 * The tag's data and the BLE protocol, with no hardware or Zephyr calls, so it runs in the unit tests.
 * Contract: docs/ble-protocol.md and tools/vectors.json.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define SCT_PROTO_VERSION 1
#define SCT_COMPANY_ID    0xFFFF /* development only */

#define SCT_BINS          16
#define SCT_LABEL_LEN     10
#define SCT_KEY_LEN       16
#define SCT_CHALLENGE_LEN 8
#define SCT_SIG_LEN       8
#define SCT_NONE          0xFF
#define SCT_TILT_NONE     0x7FFF
#define SCT_QR_TEXT_LEN   47 /* without the terminator */

/* What a signature is bound to. Commands use their opcode. */
#define SCT_TARGET_ROUTE   0x81
#define SCT_TARGET_SCALE   0x82
#define SCT_TARGET_COMMAND 0x00 /* argument of sct_tag_write() only, never signed */

enum sct_op {
	SCT_OP_IDENTIFY = 0x01,
	SCT_OP_RETIRE,
	SCT_OP_CLEAR_VOTES,
	SCT_OP_SET_TIME,
	SCT_OP_SET_CONFIG,
	SCT_OP_CLAIM,
	SCT_OP_REKEY,
	SCT_OP_FACTORY_RESET,
	SCT_OP_DFU_ENABLE,
	SCT_OP_SHIP_MODE,
	SCT_OP_LEVEL_BASE,
};

enum sct_err {
	SCT_OK = 0,
	SCT_ERR_BAD_LENGTH = 0x80,
	SCT_ERR_BAD_SIGNATURE,
	SCT_ERR_WRONG_STATE,
	SCT_ERR_NOT_PAIRING,
	SCT_ERR_BAD_VERSION,
	SCT_ERR_BAD_VALUE,
	SCT_ERR_ROUTE_MISMATCH,
	SCT_ERR_UNKNOWN_OPCODE,
	SCT_ERR_STORAGE,
};

/* State byte of Info */
enum sct_state {
	SCT_STATE_UNCLAIMED,
	SCT_STATE_IDLE,
	SCT_STATE_LIVE,
	SCT_STATE_VOTING,
	SCT_STATE_PAIRING,
	SCT_STATE_LEVEL,
};

#define SCT_FLAG_PAIRING   0x01
#define SCT_FLAG_LOW_BATT  0x02
#define SCT_FLAG_DRIFT     0x04
#define SCT_FLAG_UNCLAIMED 0x08
#define SCT_FLAG_TILTED    0x10
#define SCT_FLAG_DFU       0x20

#define SCT_PACKED __attribute__((packed))

/* Wire formats. The tag is little-endian, so these are also what gets stored. */
struct sct_route {
	uint16_t id; /* 0 = no route */
	uint8_t scale_id;
	uint8_t grade;
	char colour[12];
	char zone[12];
	char initials[4];
	uint8_t year; /* since 2000 */
	uint8_t month;
	uint8_t day;
	uint8_t flags;
} SCT_PACKED;
#define SCT_ROUTE_DAY_FIRST 0x01

struct sct_scale {
	uint8_t id;
	uint8_t count;
	char labels[SCT_BINS][SCT_LABEL_LEN];
} SCT_PACKED;

struct sct_config {
	uint8_t cooldown_s;
	uint16_t hourly_cap;
	uint8_t min_votes;
	uint16_t open_min;
	uint16_t close_min;
} SCT_PACKED;

struct sct_votes_wire {
	uint16_t route_id;
	uint8_t scale_id;
	uint8_t grade;
	uint16_t total;
	uint8_t median_x2;
	uint8_t reserved;
	uint16_t bins[SCT_BINS];
} SCT_PACKED;

struct sct_info_wire {
	uint8_t version;
	uint8_t fw[3];
	uint32_t tag_id;
	uint8_t state;
	uint8_t battery;
	uint16_t battery_mv;
	int16_t tilt;
	uint8_t rotation;
	uint8_t flags;
	uint32_t uptime_s;
} SCT_PACKED;

struct sct_advert_wire {
	uint16_t company;
	uint8_t version;
	uint32_t tag_id;
	uint16_t gym_hash;
	uint16_t route_id;
	uint8_t scale_id;
	uint8_t grade;
	uint8_t median_x2;
	uint16_t votes;
	uint8_t battery;
	uint8_t flags;
} SCT_PACKED;

struct sct_tag {
	uint32_t id;
	bool claimed;
	uint8_t key[SCT_KEY_LEN];
	struct sct_route route;
	struct sct_scale scale;
	struct sct_config cfg;
	uint16_t bins[SCT_BINS];

	/* one connection / one QR */
	uint8_t challenge[SCT_CHALLENGE_LEN];
	uint8_t qr_secret[SCT_KEY_LEN];
	bool qr_active;
};

/* What the caller must do after an accepted write */
#define SCT_FX_SAVE_ROUTE 0x0001
#define SCT_FX_SAVE_SCALE 0x0002
#define SCT_FX_SAVE_VOTES 0x0004
#define SCT_FX_SAVE_KEY   0x0008
#define SCT_FX_SAVE_CFG   0x0010
#define SCT_FX_REDRAW     0x0020 /* route, scale, votes or claim state changed */
#define SCT_FX_IDENTIFY   0x0040
#define SCT_FX_TIME       0x0080
#define SCT_FX_RESET      0x0100
#define SCT_FX_DFU        0x0200
#define SCT_FX_SHIP       0x0400
#define SCT_FX_LEVEL      0x0800

struct sct_effect {
	uint32_t fx;
	uint32_t unix_utc;
	int16_t tz_offset_min;
};

/*
 * HMAC-SHA256 over up to 4 pieces. The firmware provides it with PSA crypto (src/crypto.c), the tests with a
 * plain C version. Returns 0 on success.
 */
struct sct_buf {
	const void *data;
	size_t len;
};
int sct_hmac_sha256(const uint8_t key[SCT_KEY_LEN], const struct sct_buf *parts, size_t n, uint8_t out[32]);

void sct_tag_init(struct sct_tag *t, uint32_t id);
/* Back to unclaimed defaults; keeps the tag ID */
void sct_tag_factory_reset(struct sct_tag *t);
/* True if stored data can be trusted (used after loading from flash) */
bool sct_route_valid(const struct sct_route *r, const struct sct_scale *s);
bool sct_scale_valid(const struct sct_scale *s);
bool sct_config_valid(const struct sct_config *c);

/*
 * Apply a signed write. target: SCT_TARGET_ROUTE, SCT_TARGET_SCALE or SCT_TARGET_COMMAND. On anything but SCT_OK
 * the tag is unchanged. The caller must load a new challenge after every call, accepted or not.
 */
enum sct_err sct_tag_write(struct sct_tag *t, uint8_t target, const uint8_t *buf, size_t len,
			   struct sct_effect *fx);

uint32_t sct_votes_total(const uint16_t bins[SCT_BINS]);
uint8_t sct_votes_median_x2(const uint16_t bins[SCT_BINS]);
void sct_vote_add(struct sct_tag *t, uint8_t grade);
/* Median for display and advert: SCT_NONE until min_votes are in (D-5) */
uint8_t sct_public_median_x2(const struct sct_tag *t);
bool sct_drift(const struct sct_tag *t);

static inline bool sct_has_route(const struct sct_tag *t)
{
	return t->claimed && t->route.id != 0;
}

void sct_votes_encode(const struct sct_tag *t, struct sct_votes_wire *w);
/* extra_flags: pairing, low battery, tilted, DFU. Drift and unclaimed are added here. */
uint8_t sct_flags(const struct sct_tag *t, uint8_t extra_flags);
void sct_advert_encode(const struct sct_tag *t, uint16_t gym_hash, uint8_t battery, uint8_t extra_flags,
		       struct sct_advert_wire *w);
uint16_t sct_gym_hash(const struct sct_tag *t);
void sct_qr_text(const struct sct_tag *t, char out[SCT_QR_TEXT_LEN + 1]);
