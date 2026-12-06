/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_aplkbk_start;

typedef uint32_t __attribute__((__may_alias__)) rx_word_t;

static inline uint32_t rx_aplkbk_base(void)
{
    return *(volatile uint32_t *)&RX_aplkbk_start;
}

static inline void rx_store_word(uint32_t address, uint32_t value)
{
    *(volatile rx_word_t *)(uintptr_t)address = value;
}

uint32_t rx_ampdu_entry_fresh(void *buffer, void *length_arg)
{
    const uint32_t buffer_address = (uint32_t)(uintptr_t)buffer;
    const uint32_t length = (uint32_t)(uintptr_t)length_arg;
    const uint32_t count = length <= 15u ? 1u : length >> 3;
    uint32_t last_entry = 0;

    for (uint32_t i = 0; ; ++i) {
        uint32_t base = rx_aplkbk_base();

        if (i == count) {
            rx_store_word(last_entry + 8u, base);
            return buffer_address;
        }

        const uint32_t offset = i * 12u;
        rx_store_word(base + offset, 0x80008008u);

        base = rx_aplkbk_base();
        rx_store_word(base + offset + 4u, buffer_address + i * 8u);

        base = rx_aplkbk_base();
        rx_store_word(base + offset + 8u, base + offset + 12u);

        last_entry = rx_aplkbk_base() + offset;
    }
}
