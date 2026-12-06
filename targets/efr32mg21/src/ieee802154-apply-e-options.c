/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 enhanced option selection.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void sli_rail_fc431c63280fcec9c8f1f2616df249e6(void *handle, uint32_t mask, uint32_t options);
extern uint32_t sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed(void *handle, uint32_t mask);

uint32_t sli_rail_8fe50548d7c92364e9952b2618407b80(void *handle, uint32_t mask, uint32_t options)
{
    if (mask & 2u) {
        uint32_t required = (options >> 1) & 1u;
        uint32_t selected = (mask & 1u) ? options & 1u : sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed(handle, UINT32_C(0x40000));
        if (selected != required) {
            return 33;
        }
    }
    if (mask & 1u) {
        sli_rail_fc431c63280fcec9c8f1f2616df249e6(handle, UINT32_C(0x40000), (options & 1u) << 18);
    }
    if (mask & 4u) {
        sli_rail_fc431c63280fcec9c8f1f2616df249e6(handle, UINT32_C(0x10000000), (options & 4u) << 26);
    }
    return 0;
}
