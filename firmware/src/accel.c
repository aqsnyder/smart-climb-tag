/* LIS2DTW12 through Zephyr's lis2dw12 driver. A board without one (the DK) still runs, with N up. */
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "hw.h"

LOG_MODULE_REGISTER(accel, LOG_LEVEL_INF);

#if DT_NODE_HAS_STATUS(DT_ALIAS(accel0), okay)

#define ODR_IDLE 12 /* 12.5 Hz: enough to notice a remount, about 1 uA */
#define ODR_FAST 50

static const struct device *const dev = DEVICE_DT_GET(DT_ALIAS(accel0));
static void (*moved_cb)(void);

static void on_motion(const struct device *d, const struct sensor_trigger *trig)
{
	ARG_UNUSED(d);
	ARG_UNUSED(trig);
	moved_cb();
}

bool accel_present(void)
{
	return device_is_ready(dev);
}

static int set_odr(int hz)
{
	const struct sensor_value v = {.val1 = hz};

	return sensor_attr_set(dev, SENSOR_CHAN_ACCEL_XYZ, SENSOR_ATTR_SAMPLING_FREQUENCY, &v);
}

int accel_init(void (*moved)(void))
{
	static const struct sensor_trigger trig = {.type = SENSOR_TRIG_MOTION, .chan = SENSOR_CHAN_ACCEL_XYZ};
	struct sensor_value threshold;
	int err;

	if (!accel_present()) {
		LOG_ERR("accelerometer missing at 0x%02x", DT_REG_ADDR(DT_ALIAS(accel0)));
		return -ENODEV;
	}
	moved_cb = moved;
	/* The sensor compares the change between samples, so gravity itself doesn't count */
	sensor_ug_to_ms2(CONFIG_SCT_MOTION_THRESHOLD_MG * 1000, &threshold);
	err = sensor_attr_set(dev, SENSOR_CHAN_ACCEL_XYZ, SENSOR_ATTR_UPPER_THRESH, &threshold);
	err = err ? err : sensor_trigger_set(dev, &trig, on_motion);
	return err;
}

int accel_read(int *ax, int *ay, int *az)
{
	struct sensor_value v[3];
	int err;

	if (!accel_present()) {
		return -ENODEV;
	}
	err = sensor_sample_fetch(dev);
	err = err ? err : sensor_channel_get(dev, SENSOR_CHAN_ACCEL_XYZ, v);
	if (err) {
		return err;
	}
	*ax = sensor_ms2_to_mg(&v[0]);
	*ay = sensor_ms2_to_mg(&v[1]);
	*az = sensor_ms2_to_mg(&v[2]);
	return 0;
}

int accel_fast(bool fast)
{
	return accel_present() ? set_odr(fast ? ODR_FAST : ODR_IDLE) : -ENODEV;
}

void accel_off(void)
{
	if (accel_present()) {
		set_odr(0);
	}
}

#else

int accel_init(void (*moved)(void))
{
	ARG_UNUSED(moved);
	return -ENODEV;
}

bool accel_present(void)
{
	return false;
}

int accel_read(int *ax, int *ay, int *az)
{
	ARG_UNUSED(ax);
	ARG_UNUSED(ay);
	ARG_UNUSED(az);
	return -ENODEV;
}

int accel_fast(bool fast)
{
	ARG_UNUSED(fast);
	return -ENODEV;
}

void accel_off(void)
{
}

#endif
