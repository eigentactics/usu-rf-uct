/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_cca_chan_sel_remap(uint32_t map_addr, uint32_t rank)
{
    uint32_t channel = 0;

    for (uint32_t i = 0; i < 5; ++i) {
        uint32_t bits =
            *(const volatile uint8_t *)(uintptr_t)(map_addr + i);

        for (uint32_t bit = 0; bit < 8; ++bit, ++channel, bits >>= 1) {
            if ((bits & 1u) != 0) {
                if (rank == 0)
                    return channel;
                rank = (rank - 1u) & 0xffu;
            }
        }
    }

    return channel;
}
