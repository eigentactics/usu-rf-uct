/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint32_t adc1_channel_map(uint32_t channel);
extern uint32_t adc2_channel_map(uint32_t channel);
extern void dig_gpio_hang_up(uint32_t gpio);

typedef uint32_t (*phy_ldo_op_t)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);

static uint32_t phy_ldo_call(uint32_t arg3, uint32_t arg4, uint32_t arg5)
{
    phy_ldo_op_t op = (phy_ldo_op_t)g_phyFuns[444 / 4];
    return op(105u, 0u, 7u, arg3, arg4, arg5);
}

uint32_t phy_internal_ldo_debug(uint32_t use_adc1, uint32_t arg1,
                                uint32_t arg2, uint32_t arg3, uint32_t arg4)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60040020u;

    (void)arg1;
    (void)arg2;
    (void)arg3;
    (void)arg4;

    if (use_adc1 != 0u) {
        dig_gpio_hang_up(adc1_channel_map(3u));
        *reg = *reg | 0x80000000u;
        *reg = (*reg & 0xe1ffffffu) | 0x06000000u;
    } else {
        dig_gpio_hang_up(adc2_channel_map(0u));
        *reg = (*reg & 0xe1ffffffu) | 0x10000000u;
        *reg = *reg | 0x40000000u;
    }

    (void)phy_ldo_call(4u, 4u, 1u);
    (void)phy_ldo_call(1u, 0u, 2u);
    (void)phy_ldo_call(2u, 2u, 0u);
    return phy_ldo_call(3u, 3u, 1u);
}
