#include <zephyr/drivers/adc.h>
#include <zephyr/kernel.h>

#include "hw.h"

static const struct adc_dt_spec adc = ADC_DT_SPEC_GET(DT_NODELABEL(vbat));

int battery_init(void)
{
	return adc_is_ready_dt(&adc) ? adc_channel_setup_dt(&adc) : -ENODEV;
}

int battery_read_mv(void)
{
	int16_t raw = 0;
	struct adc_sequence seq = {.buffer = &raw, .buffer_size = sizeof(raw)};
	int32_t mv;
	int err = adc_sequence_init_dt(&adc, &seq);

	err = err ? err : adc_read_dt(&adc, &seq);
	if (err) {
		return err;
	}
	mv = raw;
	err = adc_raw_to_millivolts_dt(&adc, &mv);
	return err ? err : mv;
}

uint8_t battery_percent(int mv)
{
	/* guess: the shape of a lithium coin cell at a few uA, no measurement yet (E-3, Q-13) */
	static const struct {
		uint16_t mv;
		uint8_t percent;
	} curve[] = {{3000, 100}, {2900, 70}, {2800, 40}, {2700, 20}, {2600, 10}, {2400, 3}, {2200, 0}};

	if (mv >= curve[0].mv) {
		return 100;
	}
	for (size_t i = 1; i < ARRAY_SIZE(curve); i++) {
		if (mv >= curve[i].mv) {
			return curve[i].percent + (mv - curve[i].mv) * (curve[i - 1].percent - curve[i].percent) /
							  (curve[i - 1].mv - curve[i].mv);
		}
	}
	return 0;
}
