/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;

typedef uint32_t cca_word_t __attribute__((__may_alias__));

uint32_t r_lld_cca_chan_unused_check(void *arg)
{
    volatile uint8_t *event = (volatile uint8_t *)arg;
    uintptr_t cca_addr = (uintptr_t)p_lld_cca;
    volatile const uint8_t *cca = (volatile const uint8_t *)cca_addr;

    uint8_t event_id = event[8];
    uint8_t cca_id = cca[26];

    if (event_id == cca_id) {
        uint32_t bitmap_addr =
            *(volatile const cca_word_t *)(cca_addr + 28u);
        uint8_t channel = cca[8];
        volatile uint8_t *entry =
            (volatile uint8_t *)((uintptr_t)bitmap_addr + (channel >> 3));
        uint32_t mask = 1u << (channel & 7u);
        uint8_t bits = *entry;

        *entry = (uint8_t)(bits & ~mask);

        uint8_t flags = event[0];
        event[8] = 0;
        event[0] = (uint8_t)(flags | 4u);
    }

    return (uint32_t)(uintptr_t)arg;
}
