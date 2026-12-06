/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void set_chan_freq_sw_start(uint32_t, uint32_t, uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

uint32_t bt_tx_tone(uint32_t enable, uint32_t channel, uint32_t level)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60006110u;
    const uint32_t tone_level = (uint8_t)(level + 80u);

    if (enable != 0u) {
        set_chan_freq_sw_start(((channel + 1u) << 1) & 0xfeu,
                               0u, phy_param[0xf3]);
        *reg = (*reg & 0xfffff0ffu) | 0x00000e00u;
        *reg = *reg | 0x00030000u;
        start_tx_tone_step(1u, 0u, tone_level, 0u, 0u, 0u);
        return (uint32_t)phy_printf("BT TX TONE START!\n");
    }

    *reg = *reg & 0xfffff0ffu;
    *reg = *reg & 0xfffcffffu;
    start_tx_tone_step(0u, 0u, tone_level, 0u, 0u, 0u);
    return (uint32_t)phy_printf("BT TX TONE STOP!\n");
}
