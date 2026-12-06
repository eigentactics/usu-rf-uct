/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pio_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t __bswapsi2(uint32_t);
extern uint32_t nd6_append_option(uint32_t, const void *, uint32_t);

uint32_t nd6_append_option_pio(uint32_t packet, uint32_t prefix_address,
                              uint32_t prefix_length, uint32_t valid_lifetime,
                              uint32_t preferred_lifetime)
{
    struct {
        uint8_t type;
        uint8_t length;
        uint8_t prefix_length;
        uint8_t flags;
        uint32_t valid_lifetime;
        uint32_t preferred_lifetime;
        uint32_t reserved;
        uint8_t prefix[16];
    } option;

    option.type = 3;
    option.length = 4;
    option.prefix_length = (uint8_t)prefix_length;
    pio_memcpy(option.prefix, (const void *)(uintptr_t)prefix_address,
               sizeof option.prefix);

    option.flags = 0xc0;
    option.reserved = 0;
    option.valid_lifetime = __bswapsi2(valid_lifetime);
    option.preferred_lifetime = __bswapsi2(preferred_lifetime);

    return nd6_append_option(packet, &option, (uint32_t)sizeof option);
}
