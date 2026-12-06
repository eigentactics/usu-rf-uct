/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_aplenbk_start;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_aplenbk_start(void)
{
    return *(volatile alias_u32 *)&RX_aplenbk_start;
}

static inline void store_word(uint32_t address, uint32_t value)
{
    *(volatile alias_u32 *)(uintptr_t)address = value;
}

uint32_t rx_ampdu_entrysd_fresh(void *entries, void *size_arg)
{
    const uint32_t entry_base = (uint32_t)(uintptr_t)entries;
    const uint32_t size = (uint32_t)(uintptr_t)size_arg;
    const uint32_t count = size <= 15u ? 1u : size >> 3;
    uint32_t last_descriptor = 0;

    for (uint32_t i = 0; ; ++i) {
        uint32_t base = load_aplenbk_start();

        if (i == count) {
            store_word(last_descriptor + 8u, base);
            return entry_base;
        }

        const uint32_t offset = i * 12u;
        store_word(base + offset, UINT32_C(0x80008008));

        base = load_aplenbk_start();
        store_word(base + offset + 4u, entry_base + i * 8u);

        base = load_aplenbk_start();
        store_word(base + offset + 8u, base + offset + 12u);

        last_descriptor = load_aplenbk_start() + offset;
    }
}
