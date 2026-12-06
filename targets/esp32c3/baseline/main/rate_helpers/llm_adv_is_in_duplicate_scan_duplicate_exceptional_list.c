/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_ip_funcs_p;

/* Use an ordinary external call rather than the compiler's memcmp builtin. */
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

static uint32_t read_le32(uint32_t address)
{
    const unsigned char *p = (const unsigned char *)(uintptr_t)address;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static uint32_t read_byte(uint32_t address)
{
    return *(const unsigned char *)(uintptr_t)address;
}

uint32_t llm_adv_is_in_duplicate_scan_duplicate_exceptional_list(
    uint32_t packet, uint32_t length)
{
    typedef uint32_t (*get_config_fn)(uint32_t, uint32_t);
    get_config_fn get_config = (get_config_fn)r_ip_funcs_p[585];
    uint32_t config = get_config(packet, length);

    if (packet == 0)
        return 0;

    uint32_t flags = read_le32(config + 40);
    if (flags == 0)
        return 0;

    if (flags & 1u) {
        for (uint32_t node = read_le32(config + 44); node != 0;
             node = read_le32(node)) {
            if (compare_bytes((const void *)(uintptr_t)(node + 4),
                              (const void *)(uintptr_t)packet, 6) == 0)
                return 1;
        }
    }

    uint32_t first_type = read_byte(packet + 7);
    if (first_type == 41 && (flags & 2u)) {
        for (uint32_t node = read_le32(config + 52); node != 0;
             node = read_le32(node)) {
            if (compare_bytes((const void *)(uintptr_t)(node + 4),
                              (const void *)(uintptr_t)(packet + 8), 4) == 0)
                return 1;
        }
    }

    uint32_t tail = read_byte(packet + length - 2u) & 0xefu;
    if (tail == 0 && (flags & 4u) && first_type == 43)
        return 1;

    if ((flags & 8u) && read_le32(packet + 9) == 0x18270303u)
        return 1;
    if ((flags & 16u) && read_le32(packet + 9) == 0x18280303u)
        return 1;
    if ((flags & 32u) && read_le32(packet + 9) == 0x18590303u)
        return 1;

    if (tail != 0 || !(flags & 64u))
        return 0;

    uint32_t base = packet + 6;
    uint32_t offset = 1;
    uint32_t field_length = read_byte(base);
    uint32_t limit = length - 7u;

    /* Flipping the sign bit implements the RV32 signed comparison. */
    while (field_length != 0 &&
           (offset ^ UINT32_C(0x80000000)) <
           (limit ^ UINT32_C(0x80000000))) {
        if (read_byte(base + offset) == 36)
            return 1;
        offset += field_length;
        field_length = read_byte(base + offset);
        ++offset;
    }

    return 0;
}
