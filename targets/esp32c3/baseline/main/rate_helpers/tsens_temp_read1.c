/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"

extern uint32_t tsens_dac_to_index(uint32_t dac);
extern void tsens_dac_cal1(uint32_t result, uint32_t index);

typedef uint32_t (*read_field_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*read_sample_fn)(uint32_t);
typedef uint32_t (*apply_offset_fn)(uint32_t, int32_t);

uint32_t tsens_temp_read1(void)
{
    /* Signed first byte of each ESP32-C3 DAC table entry, in DAC index order. */
    static const int8_t dac_offset[] = { -2, -1, 0, 1, 2 };

    read_field_fn read_field = (read_field_fn)g_phyFuns->i2c_read;
    uint32_t dac = read_field(PHY_I2C_REG(I2C_SAR_ADC, I2C_SARADC_TSENS_DAC));
    uint32_t index = tsens_dac_to_index(dac & 15u);

    read_sample_fn read_sample = (read_sample_fn)g_phyFuns->tsens_code_read;
    phy_param.tsens_dac_index = (uint8_t)index;

    /* The original indirect call leaves the full index in a0. */
    uint32_t sample = read_sample(index);

    int32_t offset = dac_offset[phy_param.tsens_dac_index];
    apply_offset_fn apply_offset = (apply_offset_fn)g_phyFuns->code_to_temp;
    uint32_t result = apply_offset(sample, offset);

    tsens_dac_cal1(result, phy_param.tsens_dac_index);
    return result;
}
