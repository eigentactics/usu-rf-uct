/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint16_t dig_reg_default;
extern uint16_t dig_reg_cal;
extern uint8_t phy_param[844];
extern void ets_delay_us(uint32_t us);

typedef uint32_t (*phy_sample_fn)(uint32_t);
typedef uint32_t (*phy_read_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                                uint32_t);
typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t);
typedef uint16_t phy_halfword __attribute__((__may_alias__));

enum {
    PHY_SAMPLE_SLOT = 336 / 4,
    PHY_READ_SLOT = 440 / 4,
    PHY_WRITE_SLOT = 444 / 4
};

uint32_t tx_2400_opt(void)
{
    dig_reg_default =
        (uint16_t)((phy_read_fn)g_phyFuns[PHY_READ_SLOT])(109, 0, 6, 4, 0);
    ((phy_write_fn)g_phyFuns[PHY_WRITE_SLOT])(105, 1, 7, 3, 3, 1);

    for (uint32_t step = 0; step < 8; ++step) {
        uint32_t setting =
            (uint8_t)(*(const uint8_t *)&dig_reg_default + step);
        if (setting > 31)
            setting = 31;

        ((phy_write_fn)g_phyFuns[PHY_WRITE_SLOT])(109, 0, 6, 4, 0, setting);

        uint16_t sum = 0;
        for (uint32_t round = 0; round < 4; ++round) {
            ((phy_write_fn)g_phyFuns[PHY_WRITE_SLOT])(105, 1, 7, 1, 0, 2);
            ets_delay_us(10);

            sum = 0;
            for (uint32_t i = 0; i < 8; ++i) {
                uint32_t sample =
                    ((phy_sample_fn)g_phyFuns[PHY_SAMPLE_SLOT])(3);
                sum = (uint16_t)(sum + sample);
            }
        }

        uint32_t reference = *(const phy_halfword *)(phy_param + 222);
        /* RV32 DIV returns all ones for a zero divisor. */
        uint16_t ratio = reference
            ? (uint16_t)(((uint32_t)sum >> 3) * 100u / reference)
            : UINT16_MAX;
        if (ratio > 132)
            break;
    }

    dig_reg_cal =
        (uint16_t)((phy_read_fn)g_phyFuns[PHY_READ_SLOT])(109, 0, 6, 4, 0);
    ((phy_write_fn)g_phyFuns[PHY_WRITE_SLOT])(
        109, 0, 6, 4, 0, *(const uint8_t *)&dig_reg_default);
    ((phy_write_fn)g_phyFuns[PHY_WRITE_SLOT])(105, 1, 7, 3, 3, 0);
    return ((phy_write_fn)g_phyFuns[PHY_WRITE_SLOT])(105, 1, 7, 1, 0, 0);
}
