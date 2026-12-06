/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_word(uint32_t address)
{
    return *(const volatile alias_u32 *)(uintptr_t)address;
}

static inline void store_word(uint32_t address, uint32_t value)
{
    *(volatile alias_u32 *)(uintptr_t)address = value;
}

uint32_t _ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t(
    uint32_t resolver, uint32_t context)
{
    const uint32_t count = load_word(resolver + 4u);

    for (uint32_t i = 0; i != count; ++i) {
        const uint32_t entry = load_word(resolver) + 8u * i;

        if (load_word(entry) == 0u)
            continue;

        const uint32_t fd = load_word(entry + 4u);

        if (fd < 64u) {
            const uint32_t word = context + 4u * (fd >> 5);
            const uint32_t mask = UINT32_C(1) << (fd & 31u);

            store_word(word, load_word(word) | mask);
            store_word(word + 16u, load_word(word + 16u) | mask);
        }

        const uint32_t max_fd = load_word(context + 24u);
        if ((int32_t)max_fd < (int32_t)fd)
            store_word(context + 24u, fd);
    }

    return resolver;
}
