/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static __attribute__((used, noipa)) void
bt_bb_v2_rx_rssi_thresh_impl(uint32_t threshold, uint32_t entry_a1)
{
    volatile uint32_t *const reg0 =
        (volatile uint32_t *)(uintptr_t)0x6001c07cu;
    volatile uint32_t *const reg1 =
        (volatile uint32_t *)(uintptr_t)0x600118a0u;
    volatile uint32_t *const reg2 =
        (volatile uint32_t *)(uintptr_t)0x6001c1a0u;
    volatile uint32_t *const reg3 =
        (volatile uint32_t *)(uintptr_t)0x600118acu;

    const uint32_t field = (threshold & 0xffu) << 16;
    uint32_t value;

    value = *reg0;
    *reg0 = (value & 0xff00ffffu) | field;

    value = *reg1;
    *reg1 = (value & 0xff00ffffu) | field;

    value = *reg2;
    *reg2 = (value & 0xe01fffffu) | ((entry_a1 & 0xffu) << 21);

    value = *reg3;
    *reg3 = (value & 0x807fffffu) | ((entry_a1 & 0xffu) << 23);
}

/*
 * The original reads a1 on entry even though the public prototype has
 * only one argument. Forward both incoming registers before C code can
 * clobber a1.
 */
__attribute__((naked))
void bt_bb_v2_rx_rssi_thresh(uint32_t threshold __attribute__((unused)))
{
    __asm__("tail bt_bb_v2_rx_rssi_thresh_impl");
}
