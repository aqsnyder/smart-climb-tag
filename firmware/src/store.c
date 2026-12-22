#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/settings/settings.h>

#include "hw.h"

LOG_MODULE_REGISTER(store, LOG_LEVEL_INF);

/* Loaded here first, then checked as a whole */
static struct {
	uint8_t key[SCT_KEY_LEN];
	struct sct_route route;
	struct sct_scale scale;
	struct sct_config cfg;
	struct {
		uint16_t route_id; /* votes only count for the route they were given to */
		uint16_t bins[SCT_BINS];
	} votes;
	struct sct_cal cal;
	uint8_t reset;
	uint32_t have;
} in;

static const struct item {
	const char *name;
	void *dst;
	size_t len;
} items[] = {
	{"key", in.key, sizeof(in.key)},       {"route", &in.route, sizeof(in.route)},
	{"scale", &in.scale, sizeof(in.scale)}, {"cfg", &in.cfg, sizeof(in.cfg)},
	{"votes", &in.votes, sizeof(in.votes)}, {"cal", &in.cal, sizeof(in.cal)},
	{"reset", &in.reset, sizeof(in.reset)},
};
enum { I_KEY, I_ROUTE, I_SCALE, I_CFG, I_VOTES, I_CAL, I_RESET };

static int on_item(const char *name, size_t len, settings_read_cb read_cb, void *cb_arg)
{
	for (size_t i = 0; i < ARRAY_SIZE(items); i++) {
		if (strcmp(name, items[i].name) != 0) {
			continue;
		}
		if (len == items[i].len && read_cb(cb_arg, items[i].dst, len) == (ssize_t)len) {
			in.have |= BIT(i);
		} else {
			LOG_WRN("stored %s has the wrong size, ignored", name);
		}
		return 0;
	}
	return -ENOENT;
}
SETTINGS_STATIC_HANDLER_DEFINE(sct, "sct", NULL, on_item, NULL, NULL);

int store_init(void)
{
	return settings_subsys_init();
}

int store_load(struct sct_tag *t, struct sct_cal *cal, bool *reset_armed)
{
	int err;

	in.have = 0;
	err = settings_load_subtree("sct");
	if (err) {
		return err;
	}
	*reset_armed = (in.have & BIT(I_RESET)) && in.reset;
	if (in.have & BIT(I_CAL)) {
		*cal = in.cal;
	}
	if ((in.have & BIT(I_CFG)) && sct_config_valid(&in.cfg)) {
		t->cfg = in.cfg;
	}
	if ((in.have & BIT(I_SCALE)) && sct_scale_valid(&in.scale)) {
		t->scale = in.scale;
	}
	if (!(in.have & BIT(I_KEY))) {
		return 0;
	}
	memcpy(t->key, in.key, sizeof(t->key));
	t->claimed = true;
	if ((in.have & BIT(I_ROUTE)) && sct_route_valid(&in.route, &t->scale)) {
		t->route = in.route;
		if ((in.have & BIT(I_VOTES)) && in.votes.route_id == t->route.id) {
			memcpy(t->bins, in.votes.bins, sizeof(t->bins));
		}
	}
	return 0;
}

static int save(int i, const void *data)
{
	char path[16] = "sct/";
	int err;

	strcat(path, items[i].name);
	err = settings_save_one(path, data, items[i].len);
	if (err) {
		LOG_ERR("saving %s failed (%d)", path, err);
	}
	return err;
}

static int drop(int i)
{
	char path[16] = "sct/";

	strcat(path, items[i].name);
	return settings_delete(path);
}

int store_save(const struct sct_tag *t, uint32_t parts)
{
	int err = 0;

	/* Votes before the route: if the power goes in between, old votes can't attach to a new route */
	if (parts & SCT_FX_SAVE_VOTES) {
		struct {
			uint16_t route_id;
			uint16_t bins[SCT_BINS];
		} v = {.route_id = t->route.id};

		BUILD_ASSERT(sizeof(v) == sizeof(in.votes));
		memcpy(v.bins, t->bins, sizeof(v.bins));
		err = err ? err : save(I_VOTES, &v);
	}
	if (parts & SCT_FX_SAVE_SCALE) {
		err = err ? err : save(I_SCALE, &t->scale);
	}
	if (parts & SCT_FX_SAVE_ROUTE) {
		err = err ? err : save(I_ROUTE, &t->route);
	}
	if (parts & SCT_FX_SAVE_CFG) {
		err = err ? err : save(I_CFG, &t->cfg);
	}
	if (parts & SCT_FX_SAVE_KEY) {
		err = err ? err : save(I_KEY, t->key);
	}
	return err;
}

int store_save_cal(const struct sct_cal *cal)
{
	return save(I_CAL, cal);
}

int store_arm_reset(bool armed)
{
	uint8_t v = 1;

	return armed ? save(I_RESET, &v) : drop(I_RESET);
}

int store_factory_reset(void)
{
	static const int gone[] = {I_KEY, I_ROUTE, I_VOTES, I_SCALE, I_CFG, I_RESET};
	int err = 0;

	for (size_t i = 0; i < ARRAY_SIZE(gone); i++) {
		int e = drop(gone[i]);

		err = err ? err : e;
	}
	return err;
}
