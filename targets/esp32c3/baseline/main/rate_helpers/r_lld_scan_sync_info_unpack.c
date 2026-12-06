/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;

typedef const uint8_t *(*resolve_fn)(uint32_t);
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static const uint8_t *resolve_sync_info(uint32_t address)
{
    return ((resolve_fn)r_plf_funcs_p[47])(address);
}

static uint16_t read_le16(const uint8_t *p)
{
    const volatile uint8_t *bytes = p;
    uint16_t high = bytes[1];
    uint16_t low = bytes[0];

    return (uint16_t)((high << 8) | low);
}

uint32_t r_lld_scan_sync_info_unpack(uint32_t dest, uint32_t address)
{
    uint8_t *out = (uint8_t *)(uintptr_t)dest;
    volatile uint8_t *bytes = out;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    const uint8_t *src;
    uint16_t word;
    uint8_t channel;

    word = read_le16(resolve_sync_info(address));
    bytes[2] = (uint8_t)((word >> 13) & 1u);
    *(volatile alias_u16 *)(out + 0) = (uint16_t)(word & 0x1fffu);

    word = read_le16(resolve_sync_info((uint16_t)(address + 2u)));
    *(volatile alias_u16 *)(out + 4) = word;

    src = resolve_sync_info((uint16_t)(address + 4u));
    copy(out + 6, src, 5);
    channel = bytes[10];
    bytes[10] = (uint8_t)(channel & 31u);
    bytes[11] = (uint8_t)(channel >> 5);

    src = resolve_sync_info((uint16_t)(address + 9u));
    copy(out + 12, src, 4);

    src = resolve_sync_info((uint16_t)(address + 13u));
    copy(out + 16, src, 3);

    word = read_le16(resolve_sync_info((uint16_t)(address + 16u)));
    *(volatile alias_u16 *)(out + 20) = word;

    return *(volatile alias_u16 *)(out + 0) != 0u
        && *(volatile alias_u16 *)(out + 4) >= 6u;
}
