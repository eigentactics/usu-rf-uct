/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t gcmp[];

static inline __attribute__((always_inline)) uint16_t load_le16(const uint8_t *p)
{
    uint16_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint32_t load_le32(const uint8_t *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) void store_le16(uint8_t *p, uint16_t v)
{
    uint16_t stored = v;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

static inline __attribute__((always_inline)) void store_le32(uint8_t *p, uint32_t v)
{
    uint32_t stored = v;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

int gcmp_encap(uint8_t *ctx, uint8_t *packet, uint8_t key_flags)
{
    uint8_t *buffer = (uint8_t *)(uintptr_t)load_le32(packet + 4);
    uint32_t header_len = gcmp[1];
    uint32_t header_addr = load_le32(buffer + 4) - header_len;
    uint8_t *header = (uint8_t *)(uintptr_t)header_addr;

    store_le32(buffer + 4, header_addr);
    store_le16(packet + 22,
               (uint16_t)(load_le16(packet + 22) + header_len));

    uint32_t old_low = load_le32(ctx + 152);
    uint32_t high = load_le32(ctx + 156);
    uint32_t low = old_low + 3u;
    high += (uint32_t)(low < old_low);
    store_le32(ctx + 152, low);
    store_le32(ctx + 156, high);

    header[0] = (uint8_t)low;
    low = load_le32(ctx + 152);
    header[2] = 0;
    header[3] = (uint8_t)(key_flags | 0x20u);
    header[1] = (uint8_t)(low >> 8);
    header[4] = (uint8_t)load_le16(ctx + 154);
    header[5] = ctx[155];
    header[6] = (uint8_t)load_le32(ctx + 156);
    header[7] = (uint8_t)(load_le32(ctx + 156) >> 8);

    return 1;
}
