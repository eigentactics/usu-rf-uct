/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

extern uint32_t phy_set_tsens_power(uint32_t) __attribute__((weak));

static const uint8_t phy_tsens_attribute[30] = {
    0xfe, 0x05, 0x32, 0x00, 0x7d, 0x00,
    0xff, 0x07, 0x14, 0x00, 0x64, 0x00,
    0x00, 0x0f, 0xf6, 0xff, 0x50, 0x00,
    0x01, 0x0b, 0xe2, 0xff, 0x32, 0x00,
    0x02, 0x0a, 0xd8, 0xff, 0x14, 0x00
};

typedef void (*tsens_config_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);

uint32_t rom2_tsens_read_init1(uint32_t configure, uint32_t index)
{
    if (configure != 0) {
        uint32_t offset = index * UINT32_C(6);
        tsens_config_fn config = (tsens_config_fn)g_phyFuns->i2c_write_mask;

        config(
            PHY_I2C_FIELD(I2C_SAR_ADC, I2C_SARADC_TSENS_DAC), phy_tsens_attribute[offset + 1]);
    }

    volatile uint32_t *const perip_clk_en1 =
        (volatile uint32_t *)(uintptr_t)SYSTEM_PERIP_CLK_EN1_REG;
    volatile uint32_t *const perip_rst_en1 =
        (volatile uint32_t *)(uintptr_t)SYSTEM_PERIP_RST_EN1_REG;
    volatile uint32_t *const tsens_ctrl2 =
        (volatile uint32_t *)(uintptr_t)APB_SARADC_APB_TSENS_CTRL2_REG;

    *perip_clk_en1 |= SYSTEM_TSENS_CLK_EN;
    *perip_rst_en1 &= ~SYSTEM_TSENS_RST;
    *tsens_ctrl2 |= APB_SARADC_TSENS_CLK_SEL;

    return phy_set_tsens_power(1);
}
