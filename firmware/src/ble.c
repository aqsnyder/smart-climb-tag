/* GATT service, advertising and the firmware-update gate. Contract: docs/ble-protocol.md. */
#include <string.h>

#include <app_version.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/services/bas.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/mgmt/mcumgr/mgmt/callbacks.h>
#include <zephyr/mgmt/mcumgr/mgmt/mgmt.h>
#include <zephyr/mgmt/mcumgr/transport/smp_bt.h>

#include "app.h"

LOG_MODULE_REGISTER(ble, LOG_LEVEL_INF);

/* A phone that connects and goes away must not hold the only connection (and the battery) */
#define IDLE_DISCONNECT_S 60

#define SCT_UUID(n) BT_UUID_128_ENCODE(0xd9bd0000 + (n), 0x9bb1, 0x4bb4, 0xb442, 0x86f6ee48ead6)
static const struct bt_uuid_128 uuid_service = BT_UUID_INIT_128(SCT_UUID(1));
static const struct bt_uuid_128 uuid_challenge = BT_UUID_INIT_128(SCT_UUID(2));
static const struct bt_uuid_128 uuid_route = BT_UUID_INIT_128(SCT_UUID(3));
static const struct bt_uuid_128 uuid_votes = BT_UUID_INIT_128(SCT_UUID(4));
static const struct bt_uuid_128 uuid_command = BT_UUID_INIT_128(SCT_UUID(5));
static const struct bt_uuid_128 uuid_scale = BT_UUID_INIT_128(SCT_UUID(6));
static const struct bt_uuid_128 uuid_info = BT_UUID_INIT_128(SCT_UUID(7));

static struct bt_conn *conn;
static K_MUTEX_DEFINE(conn_lock);
static uint8_t last_result;
static bool stopped;
static atomic_t restart; /* a connection came and went, which stops the advertising */

static void idle_disconnect(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(idle_work, idle_disconnect);

static void touch(void)
{
	k_work_reschedule(&idle_work, K_SECONDS(IDLE_DISCONNECT_S));
}

/* ---------------------------------------------------------------- characteristics */
struct challenge_wire {
	uint8_t challenge[SCT_CHALLENGE_LEN];
	uint8_t result;
} SCT_PACKED;

/* Lock held. If the random source fails the old challenge is wiped, and an all-zero one never verifies below. */
static bool new_challenge(void)
{
	if (crypto_random(app.tag.challenge, SCT_CHALLENGE_LEN) != 0) {
		memset(app.tag.challenge, 0, SCT_CHALLENGE_LEN);
		return false;
	}
	return true;
}

static bool challenge_set(void)
{
	static const uint8_t zero[SCT_CHALLENGE_LEN];

	return memcmp(app.tag.challenge, zero, sizeof(zero)) != 0;
}

static ssize_t read_challenge(struct bt_conn *c, const struct bt_gatt_attr *attr, void *buf, uint16_t len,
			      uint16_t offset)
{
	struct challenge_wire w;

	touch();
	app_lock();
	memcpy(w.challenge, app.tag.challenge, sizeof(w.challenge));
	w.result = last_result;
	app_unlock();
	return bt_gatt_attr_read(c, attr, buf, len, offset, &w, sizeof(w));
}

static ssize_t read_route(struct bt_conn *c, const struct bt_gatt_attr *attr, void *buf, uint16_t len,
			  uint16_t offset)
{
	struct sct_route r;

	touch();
	app_lock();
	r = app.tag.route;
	app_unlock();
	return bt_gatt_attr_read(c, attr, buf, len, offset, &r, sizeof(r));
}

static ssize_t read_votes(struct bt_conn *c, const struct bt_gatt_attr *attr, void *buf, uint16_t len,
			  uint16_t offset)
{
	struct sct_votes_wire w;

	touch();
	app_lock();
	sct_votes_encode(&app.tag, &w);
	app_unlock();
	return bt_gatt_attr_read(c, attr, buf, len, offset, &w, sizeof(w));
}

static ssize_t read_scale(struct bt_conn *c, const struct bt_gatt_attr *attr, void *buf, uint16_t len,
			  uint16_t offset)
{
	struct sct_scale s;

	touch();
	app_lock();
	s = app.tag.scale;
	app_unlock();
	return bt_gatt_attr_read(c, attr, buf, len, offset, &s, sizeof(s));
}

static ssize_t read_info(struct bt_conn *c, const struct bt_gatt_attr *attr, void *buf, uint16_t len,
			 uint16_t offset)
{
	struct sct_info_wire w;

	touch();
	app_lock();
	app_info(&w);
	app_unlock();
	return bt_gatt_attr_read(c, attr, buf, len, offset, &w, sizeof(w));
}

static void notify_challenge(void);

/* The three signed characteristics; user_data holds the target */
static ssize_t write_signed(struct bt_conn *c, const struct bt_gatt_attr *attr, const void *buf, uint16_t len,
			    uint16_t offset, uint8_t flags)
{
	uint8_t target = (uint8_t)(uintptr_t)attr->user_data;
	struct sct_effect fx = {0};
	enum sct_err err;

	ARG_UNUSED(c);
	touch();
	if (offset != 0 || (flags & BT_GATT_WRITE_FLAG_PREPARE)) {
		return BT_GATT_ERR(BT_ATT_ERR_INVALID_OFFSET); /* no long writes */
	}

	app_lock();
	err = challenge_set() ? sct_tag_write(&app.tag, target, buf, len, &fx) : SCT_ERR_BAD_SIGNATURE;
	new_challenge();
	if (err == SCT_OK && store_save(&app.tag, fx.fx) != 0) {
		err = SCT_ERR_STORAGE; /* applied, but lost with the battery */
	}
	last_result = err;
	if (fx.fx) {
		app_effect(&fx);
	}
	app_unlock();

	LOG_INF("write 0x%02x, %u bytes: 0x%02x", target, len, err);
	notify_challenge();
	return err == SCT_OK ? len : BT_GATT_ERR(err);
}

#define READ_NOTIFY (BT_GATT_CHRC_READ | BT_GATT_CHRC_NOTIFY)
#define READ_WRITE  (BT_GATT_CHRC_READ | BT_GATT_CHRC_WRITE)
#define RW_PERM     (BT_GATT_PERM_READ | BT_GATT_PERM_WRITE)
#define CCC         BT_GATT_CCC(NULL, BT_GATT_PERM_READ | BT_GATT_PERM_WRITE)

BT_GATT_SERVICE_DEFINE(sct_svc, BT_GATT_PRIMARY_SERVICE(&uuid_service),
	BT_GATT_CHARACTERISTIC(&uuid_challenge.uuid, READ_NOTIFY, BT_GATT_PERM_READ, read_challenge, NULL, NULL), CCC,
	BT_GATT_CHARACTERISTIC(&uuid_route.uuid, READ_WRITE, RW_PERM, read_route, write_signed,
			       (void *)SCT_TARGET_ROUTE),
	BT_GATT_CHARACTERISTIC(&uuid_votes.uuid, READ_NOTIFY, BT_GATT_PERM_READ, read_votes, NULL, NULL), CCC,
	BT_GATT_CHARACTERISTIC(&uuid_command.uuid, BT_GATT_CHRC_WRITE, BT_GATT_PERM_WRITE, NULL, write_signed,
			       (void *)SCT_TARGET_COMMAND),
	BT_GATT_CHARACTERISTIC(&uuid_scale.uuid, READ_WRITE, RW_PERM, read_scale, write_signed,
			       (void *)SCT_TARGET_SCALE),
	BT_GATT_CHARACTERISTIC(&uuid_info.uuid, READ_NOTIFY, BT_GATT_PERM_READ, read_info, NULL, NULL), CCC);

/*
 * A reference to use without conn_lock: a notify can wait for a buffer that only comes back once the Bluetooth
 * thread, which needs conn_lock in its callbacks, has run.
 */
static struct bt_conn *get_conn(void)
{
	struct bt_conn *c;

	k_mutex_lock(&conn_lock, K_FOREVER);
	c = conn ? bt_conn_ref(conn) : NULL;
	k_mutex_unlock(&conn_lock);
	return c;
}

static void notify(const struct bt_uuid_128 *uuid, const void *data, uint16_t len)
{
	struct bt_conn *c = get_conn();

	if (c) {
		/* Not subscribed is not an error here */
		(void)bt_gatt_notify_uuid(c, &uuid->uuid, sct_svc.attrs, data, len);
		bt_conn_unref(c);
	}
}

static void disconnect(void)
{
	struct bt_conn *c = get_conn();

	if (c) {
		bt_conn_disconnect(c, BT_HCI_ERR_REMOTE_USER_TERM_CONN);
		bt_conn_unref(c);
	}
}

static void notify_challenge(void)
{
	struct challenge_wire w;

	app_lock();
	memcpy(w.challenge, app.tag.challenge, sizeof(w.challenge));
	w.result = last_result;
	app_unlock();
	notify(&uuid_challenge, &w, sizeof(w));
}

/* ---------------------------------------------------------------- connection */
static void idle_disconnect(struct k_work *work)
{
	ARG_UNUSED(work);

	bool dfu;

	app_lock();
	dfu = app.dfu_until > k_uptime_get(); /* the upload doesn't touch our characteristics */
	app_unlock();
	if (dfu) {
		touch();
		return;
	}
	LOG_INF("idle, disconnecting");
	disconnect();
}

static void on_connected(struct bt_conn *c, uint8_t err)
{
	if (err) {
		return;
	}
	k_mutex_lock(&conn_lock, K_FOREVER);
	conn = bt_conn_ref(c);
	k_mutex_unlock(&conn_lock);
	app_lock();
	new_challenge();
	last_result = SCT_OK;
	app_unlock();
	touch();
	LOG_INF("connected");
}

static void on_disconnected(struct bt_conn *c, uint8_t reason)
{
	ARG_UNUSED(c);
	k_mutex_lock(&conn_lock, K_FOREVER);
	if (conn) {
		bt_conn_unref(conn);
		conn = NULL;
	}
	k_mutex_unlock(&conn_lock);
	k_work_cancel_delayable(&idle_work);
	LOG_INF("disconnected (0x%02x)", reason);
}

static const struct sct_effect advert_again; /* no effect bits: only wakes the main loop */

static void on_recycled(void)
{
	/* The connection object is free: advertising can start again */
	atomic_set(&restart, 1);
	app_effect(&advert_again);
}

BT_CONN_CB_DEFINE(conn_callbacks) = {
	.connected = on_connected,
	.disconnected = on_disconnected,
	.recycled = on_recycled,
};

bool ble_connected(void)
{
	bool c;

	k_mutex_lock(&conn_lock, K_FOREVER);
	c = conn != NULL;
	k_mutex_unlock(&conn_lock);
	return c;
}

/* ---------------------------------------------------------------- advertising */
enum adv_state { ADV_OFF, ADV_SLOW, ADV_FAST };

static enum adv_state advertising;

static int start_advertising(enum adv_state want, const struct sct_advert_wire *w, const char *name)
{
	const struct bt_data ad[] = {
		BT_DATA_BYTES(BT_DATA_FLAGS, BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR),
		BT_DATA(BT_DATA_MANUFACTURER_DATA, w, sizeof(*w)),
	};
	const struct bt_data sd[] = {
		BT_DATA_BYTES(BT_DATA_UUID128_ALL, SCT_UUID(1)),
		BT_DATA(BT_DATA_NAME_COMPLETE, name, strlen(name)),
	};
	uint32_t ms = want == ADV_FAST ? CONFIG_SCT_ADV_FAST_INTERVAL_MS : CONFIG_SCT_ADV_INTERVAL_MS;
	uint32_t units = ms * 8 / 5; /* of 0.625 ms */
	const struct bt_le_adv_param param = BT_LE_ADV_PARAM_INIT(BT_LE_ADV_OPT_CONN, units, units + units / 16, NULL);

	if (advertising == want) {
		return bt_le_adv_update_data(ad, ARRAY_SIZE(ad), sd, ARRAY_SIZE(sd));
	}
	if (advertising != ADV_OFF) {
		bt_le_adv_stop();
	}
	return bt_le_adv_start(&param, ad, ARRAY_SIZE(ad), sd, ARRAY_SIZE(sd));
}

void ble_refresh(bool quiet)
{
	/* What the phones were last told, so an idle pass of the main loop costs no radio work */
	static struct sct_advert_wire sent_ad;
	static struct sct_votes_wire sent_votes;
	static struct sct_info_wire sent_info;
	struct sct_advert_wire ad;
	struct sct_votes_wire votes;
	struct sct_info_wire info;
	char name[12];
	bool pairing;
	int err;

	app_lock();
	sct_advert_encode(&app.tag, sct_gym_hash(&app.tag), app.battery, app_flags(), &ad);
	sct_votes_encode(&app.tag, &votes);
	app_info(&info);
	pairing = app.tag.qr_active;
	app_unlock();

	if (IS_ENABLED(CONFIG_BT_BAS) && bt_bas_get_battery_level() != ad.battery) {
		bt_bas_set_battery_level(ad.battery);
	}
	if (stopped) {
		return;
	}
	if (ble_connected()) {
		advertising = ADV_OFF; /* the controller stopped it when the phone connected */
		if (memcmp(&votes, &sent_votes, sizeof(votes)) != 0) {
			sent_votes = votes;
			notify(&uuid_votes, &votes, sizeof(votes));
		}
		if (memcmp(&info, &sent_info, offsetof(struct sct_info_wire, uptime_s)) != 0) {
			sent_info = info;
			notify(&uuid_info, &info, sizeof(info));
		}
		return;
	}
	if (quiet && !pairing) {
		if (advertising != ADV_OFF) {
			bt_le_adv_stop();
			advertising = ADV_OFF;
		}
		return;
	}

	enum adv_state want = pairing ? ADV_FAST : ADV_SLOW;

	if (advertising == want && !atomic_get(&restart) && memcmp(&ad, &sent_ad, sizeof(ad)) == 0) {
		return;
	}
	atomic_set(&restart, 0);

	snprintk(name, sizeof(name), "SCT-%04X", (unsigned int)(ad.tag_id & 0xFFFF));
	err = start_advertising(want, &ad, name);
	if (err == -EAGAIN) { /* it had stopped under us: a phone came and went */
		advertising = ADV_OFF;
		err = start_advertising(want, &ad, name);
	}
	if (err && err != -EALREADY) {
		advertising = ADV_OFF;
		LOG_WRN("advertising failed (%d)", err);
		return;
	}
	advertising = want;
	sent_ad = ad;
}

void ble_stop(void)
{
	stopped = true;
	bt_le_adv_stop();
	disconnect();
	for (int i = 0; i < 20 && ble_connected(); i++) {
		k_msleep(100);
	}
	bt_disable();
}

/* ---------------------------------------------------------------- firmware update gate */
static enum mgmt_cb_return on_smp(uint32_t event, enum mgmt_cb_return prev, int32_t *rc, uint16_t *group,
				  bool *abort_more, void *data, size_t size)
{
	ARG_UNUSED(event);
	ARG_UNUSED(prev);
	ARG_UNUSED(group);
	ARG_UNUSED(abort_more);
	ARG_UNUSED(data);
	ARG_UNUSED(size);
	if (app_dfu_open()) {
		return MGMT_CB_OK;
	}
	*rc = MGMT_ERR_EACCESSDENIED;
	return MGMT_CB_ERROR_RC;
}
static struct mgmt_callback smp_gate = {.callback = on_smp, .event_id = MGMT_EVT_OP_CMD_RECV};

int ble_init(void)
{
	mgmt_callback_register(&smp_gate);
	return bt_enable(NULL);
}
