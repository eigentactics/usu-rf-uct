/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_get_rxdone(uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

uint32_t rw_le_pq_get_payload(uint32_t status_addr, uint32_t payload_addr)
{
    const volatile uint32_t *status =
        (const volatile uint32_t *)(uintptr_t)status_addr;
    uint32_t flags = status[0];
    uint32_t done = rw_le_v9_get_rxdone(status_addr, payload_addr);

    if (done == 0 || (flags & (UINT32_C(1) << 16)) != 0)
        return done;

    uint32_t descriptor = status[1];
    uint32_t word_count = ((descriptor >> 10) & 63u)
                        + (((descriptor >> 8) & 3u) != 0u);

    if (word_count != 0) {
        volatile uint32_t scratch[(word_count + 3u) & ~3u];

        for (uint32_t i = 0; i < word_count; ++i) {
            const volatile uint32_t *src =
                (const volatile uint32_t *)(uintptr_t)(payload_addr + 4u * i);
            uint32_t word = *src;
            scratch[i] = word;
            phy_printf("%x ", (unsigned int)word);
        }
    }

    return (uint32_t)phy_printf("\n");
}
