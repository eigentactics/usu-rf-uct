/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_rx_force(uint32_t);

uint32_t force_rx_gain(uint32_t enable, uint32_t gain, uint32_t select)
{
    bt_rx_force(enable & select);

    uint32_t gain_bits = gain << 24;
    uint32_t enable_bit = (enable & UINT32_C(1)) << 23;
    volatile uint32_t *gain_reg = (volatile uint32_t *)(uintptr_t)
        (select != 0 ? UINT32_C(0x60011840) : UINT32_C(0x6001c02c));

    uint32_t value = *gain_reg;
    *gain_reg = (value & UINT32_C(0x00ffffff)) | gain_bits;

    value = *gain_reg;
    *gain_reg = value & UINT32_C(0xff7fffff);

    value = *gain_reg;
    *gain_reg = (value & UINT32_C(0xff7fffff)) | enable_bit;

    if (select != 0) {
        volatile uint32_t *control_reg =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x60011054);
        value = *control_reg;
        *control_reg = (value & UINT32_C(0xffff7fff)) |
                       ((~enable & UINT32_C(1)) << 15);
    }

    return gain_bits;
}
