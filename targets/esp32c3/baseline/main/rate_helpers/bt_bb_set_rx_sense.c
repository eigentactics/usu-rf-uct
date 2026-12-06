/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_bb_v2_rx_rssi_thresh(int32_t, int32_t);

void bt_bb_set_rx_sense(uint32_t enable, uint32_t mode, uint32_t sense)
{
    if (enable == 0u) {
        bt_bb_v2_rx_rssi_thresh(-100, -110);
        return;
    }

    if (mode <= 1u) {
        volatile uint32_t *const reg1 =
            (volatile uint32_t *)(uintptr_t)0x6001c07cu;
        volatile uint32_t *const reg2 =
            (volatile uint32_t *)(uintptr_t)0x600118a0u;
        const uint32_t shifted = sense << 16;

        *reg1 = (*reg1 & 0xff00ffffu) | shifted;
        *reg2 = (*reg2 & 0xff00ffffu) | shifted;
        return;
    }

    if (((mode - 2u) & 0xffu) <= 1u) {
        volatile uint32_t *const reg1 =
            (volatile uint32_t *)(uintptr_t)0x6001c1a0u;
        volatile uint32_t *const reg2 =
            (volatile uint32_t *)(uintptr_t)0x600118acu;

        *reg1 = (*reg1 & 0xe01fffffu) | (sense << 21);
        *reg2 = (*reg2 & 0x807fffffu) | (sense << 23);
    }
}
