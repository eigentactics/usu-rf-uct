/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"
#include "phy/phy_param.h"

typedef int16_t phy_halfword __attribute__((__may_alias__));
typedef uint32_t (*phy_noise_set_fn)(int32_t);

static int32_t noise_load(unsigned offset)
{
    return *(const phy_halfword *)(PHY_PARAM_BYTES + offset);
}

static void noise_store(unsigned offset, int32_t value)
{
    *(phy_halfword *)(PHY_PARAM_BYTES + offset) = (int16_t)value;
}

uint32_t rom_noise_check_loop(uint32_t mode, uint32_t apply)
{
    volatile uint32_t *const reg_d044 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_BB_BASE + 0x44u);
    volatile uint32_t *const reg_d050 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_BB_BASE + 0x50u);
    volatile uint32_t *const reg_c018 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x18u);
    volatile uint32_t *const reg_c050 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x50u);
    uint32_t result = mode;

    *reg_d044 &= ~UINT32_C(1);
    *reg_d050 |= UINT32_C(1);
    *reg_c018 |= UINT32_C(0x08000000);
    *reg_c018 &= ~UINT32_C(0x08000000);

    uint32_t raw = *reg_c050 & UINT32_C(1023);
    int32_t measured = (int32_t)raw - 1024;
    noise_store(172, measured);
    int32_t previous = noise_load(504);

    if (mode == 255u) {
        result = (uint32_t)phy_printf("noise value: %d, %d, %d\n",
                                      (int)measured, (int)previous,
                                      (int)noise_load(356));
    }

    if (raw >= 621u && raw <= 683u) {
        int32_t target = measured;
        if (target < -392)
            target = -392;
        if (target > -352)
            target = -352;

        if (previous < target) {
            noise_store(504, (target + 3 * previous - 2) / 4);
        } else if (previous > target) {
            if (target < previous - 16)
                noise_store(504, previous - 12);
            else
                noise_store(504, (3 * target + previous - 2) / 4);
        }

        uint8_t adjust = PHY_PARAM_BYTES[171];
        int32_t old_setting = noise_load(356);
        int32_t new_setting = noise_load(504);

        if (adjust != 0 && new_setting >= -383)
            new_setting = (new_setting - 384) / 2;

        if (adjust != 0 ||
            new_setting > old_setting + 4 ||
            new_setting < old_setting - 4) {
            noise_store(356, new_setting);

            if (apply != 0) {
                phy_noise_set_fn set_noise = (phy_noise_set_fn)g_phyFuns->set_noise_floor;
                result = set_noise(noise_load(356));
                if (mode == 255u) {
                    result = (uint32_t)phy_printf(
                        "rx noise set : old=%d, new=%d\n",
                        (int)old_setting, (int)noise_load(356));
                }
            }
        }
    }

    *reg_d044 |= UINT32_C(1);
    return result;
}
