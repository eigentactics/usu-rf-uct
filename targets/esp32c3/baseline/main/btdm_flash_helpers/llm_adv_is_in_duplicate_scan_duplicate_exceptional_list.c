/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * This reference must bind to llm.o's data anchor. If the replacement is
 * linked as a separate object, expose the local .LANCHOR0 symbol (or an
 * alias at the same address) when preparing llm.o for linking.
 */
extern const unsigned char llm_data_anchor[] __asm__("w59_llm_LANCHOR0");

extern int llm_external_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static inline uint32_t llm_load_word(uintptr_t address)
{
    uint32_t value;

    /* Preserve the RV32 word access, including the load at packet + 9. */
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r" (value) : "r" (address) : "memory");
    return value;
}

static inline uint8_t llm_load_byte(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

int llm_adv_is_in_duplicate_scan_duplicate_exceptional_list(
    const void *packet, uint32_t length)
{
    if (packet == NULL)
        return 0;

    const uintptr_t base = (uintptr_t)packet;
    const uintptr_t env = llm_load_word((uintptr_t)llm_data_anchor);
    const uint32_t flags = llm_load_word(env + 40u);

    if (flags == 0)
        return 0;

    if (flags & 1u) {
        uintptr_t node = llm_load_word(env + 44u);
        while (node != 0) {
            if (llm_external_memcmp((const void *)(node + 4u), packet, 6) == 0)
                return 1;
            node = llm_load_word(node);
        }
    }

    const uint8_t type = llm_load_byte(base + 7u);
    if (type == 0x29u && (flags & 2u)) {
        uintptr_t node = llm_load_word(env + 52u);
        while (node != 0) {
            if (llm_external_memcmp((const void *)(node + 4u),
                                    (const void *)(base + 8u), 4) == 0)
                return 1;
            node = llm_load_word(node);
        }
    }

    const unsigned tail = llm_load_byte(base + length - 2u) & 0xefu;
    if (tail == 0 && (flags & 4u) && type == 0x2bu)
        return 1;

    if ((flags & 8u) && llm_load_word(base + 9u) == UINT32_C(0x18270303))
        return 1;
    if ((flags & 16u) && llm_load_word(base + 9u) == UINT32_C(0x18280303))
        return 1;
    if ((flags & 32u) && llm_load_word(base + 9u) == UINT32_C(0x18590303))
        return 1;

    if (tail != 0 || !(flags & 64u))
        return 0;

    const uintptr_t start = base + 6u;
    uintptr_t cursor = start + 1u;
    uint8_t field_length = llm_load_byte(start);
    const uint32_t limit = length - 7u;
    const uint32_t sign_bit = UINT32_C(0x80000000);

    /* Flipping the sign bit implements RV32 BLT with unsigned arithmetic. */
    while (field_length != 0 &&
           (((uint32_t)(cursor - start) ^ sign_bit) < (limit ^ sign_bit))) {
        if (llm_load_byte(cursor) == 0x24u)
            return 1;
        cursor += field_length;
        field_length = llm_load_byte(cursor);
        ++cursor;
    }

    return 0;
}
