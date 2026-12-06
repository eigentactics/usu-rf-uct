/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *rio_memset(void *, int, size_t) __asm__("memset");
extern void *rio_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t rio_bswap32(uint32_t) __asm__("__bswapsi2");
extern uint32_t nd6_append_option(uint32_t, const void *, uint32_t);

uint32_t nd6_append_option_rio(uint32_t packet, uint32_t prefix_address,
                               uint32_t prefix_length, uint32_t lifetime,
                               uint32_t preference)
{
    struct {
        uint8_t type;
        uint8_t length;
        uint8_t prefix_length;
        uint8_t flags;
        uint32_t lifetime;
        uint8_t prefix[16];
    } option;
    uint32_t prefix_bytes = prefix_length >> 3;

    rio_memset((unsigned char *)&option + 3, 0, 21);
    option.type = 24;
    option.length = 2;
    option.prefix_length = (uint8_t)prefix_length;
    rio_memcpy(option.prefix, (const void *)(uintptr_t)prefix_address,
               prefix_bytes);
    option.flags = (uint8_t)((option.flags & 0xe7u) |
                             ((preference & 3u) << 3));
    option.lifetime = rio_bswap32(lifetime);

    return nd6_append_option(packet, &option, prefix_bytes + 8u);
}
