/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void set_chan_freq_sw_start(uint32_t, uint32_t, uint32_t);

void bt_set_chn(uint32_t channel)
{
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x6000e0c4u;

    *reg |= 0x02000000u;
    set_chan_freq_sw_start(channel & 0xffu, 0u, 0u);
}
