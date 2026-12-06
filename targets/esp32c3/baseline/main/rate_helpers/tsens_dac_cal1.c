/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

static const uint8_t tsens_attributes[] = {
    0xfe, 0x05, 0x32, 0x00, 0x7d, 0x00,
    0xff, 0x07, 0x14, 0x00, 0x64, 0x00,
    0x00, 0x0f, 0xf6, 0xff, 0x50, 0x00,
    0x01, 0x0b, 0xe2, 0xff, 0x32, 0x00,
    0x02, 0x0a, 0xd8, 0xff, 0x14, 0x00
};

static int32_t read_signed_le16(const uint8_t *p)
{
    int32_t value = (int32_t)p[0] | ((int32_t)p[1] << 8);
    return value < 0x8000 ? value : value - 0x10000;
}

uint32_t tsens_dac_cal1(uint32_t temperature, uint32_t index)
{
    const uint32_t offset = index * UINT32_C(6);
    const uint8_t *entry = tsens_attributes + offset;
    const int32_t temp = (int32_t)temperature;
    uint32_t dac;

    if (temp >= read_signed_le16(entry + 2) &&
        temp <= read_signed_le16(entry + 4))
        return entry[1];

    if (temp > 99)
        dac = 5;
    else if (temp > 79)
        dac = 7;
    else if (temp >= -9)
        dac = 15;
    else if (temp < -29)
        dac = 10;
    else
        dac = 11;

    typedef void (*phy_write_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);
    ((phy_write_fn)g_phyFuns->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_SAR_ADC, I2C_SARADC_TSENS_DAC), dac);

    return dac;
}
