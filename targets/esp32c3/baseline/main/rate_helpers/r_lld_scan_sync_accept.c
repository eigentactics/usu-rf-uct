/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_sync_env[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;

/* Use the external routines even when the copy size is known. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t halfword_alias __attribute__((__may_alias__));
typedef uint32_t word_alias __attribute__((__may_alias__));

typedef uint32_t (*exchange_address_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static uint8_t read_byte(uint32_t address)
{
    return *(const volatile uint8_t *)(uintptr_t)address;
}

static uint16_t read_halfword(uint32_t address)
{
    return *(const volatile halfword_alias *)(uintptr_t)address;
}

static uint32_t read_word(uint32_t address)
{
    return *(const volatile word_alias *)(uintptr_t)address;
}

static void write_byte(uint32_t address, uint8_t value)
{
    *(volatile uint8_t *)(uintptr_t)address = value;
}

static uint32_t exchange_address(uint32_t offset)
{
    return ((exchange_address_fn)r_plf_funcs_p[188 / 4])(offset);
}

uint32_t r_lld_scan_sync_accept(uint32_t scan_index, uint32_t rx_index,
                               uint32_t address_type, uint32_t address_lo,
                               uint32_t address_hi, uint32_t sid)
{
    const uint32_t sync_slot = (uint32_t)(uintptr_t)lld_scan_sync_env;
    const uint32_t address_words[2] = { address_lo, address_hi };
    uint32_t sync = read_word(sync_slot);
    uint8_t mode = read_byte(sync + 1u);
    uint32_t scan = read_word((uint32_t)(uintptr_t)lld_scan_env);

    if (mode == 1u) {
        uint32_t scan_entry = read_word(scan + 4u * scan_index);
        if (read_byte(scan_entry + 68u) == 0u)
            return 0;

        uint32_t rx_base = exchange_address(0x1000u);
        if ((read_halfword(rx_base + 20u * rx_index + 2u) & 0x0400u) == 0u)
            return 0;

        uint32_t list_pointer = read_word(0x6003113cu);
        if ((list_pointer & 0xffff0000u) != 0u)
            ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "lld_scan.c", 0x1c63u);

        uint32_t start = (uint8_t)(((list_pointer & 0xffffu) - 0xc00u) >> 3);
        uint32_t index = start;
        for (;;) {
            index = index == 0u ? 11u : index - 1u;
            uint32_t entry_offset = 8u * index;
            uint32_t list_base = exchange_address(0xc00u);

            if ((read_halfword(list_base + entry_offset) & 0x8000u) != 0u) {
                list_base = exchange_address(0xc00u);
                if ((read_halfword(list_base + entry_offset) & 1u) == 0u)
                    return 0;

                sync = read_word(sync_slot);
                copy_bytes((void *)(uintptr_t)(sync + 4u), address_words, 6u);
                write_byte(sync + 3u, (uint8_t)address_type);

                uint32_t mask_address =
                    (uint32_t)(uintptr_t)p_lld_env + 188u + 2u * index;
                return (read_halfword(mask_address) >> (sid & 31u)) & 1u;
            }

            if (index == start)
                return 0;
        }
    }

    if (read_byte(scan + 22u) != 0u) {
        uint32_t rx_offset = 20u * rx_index + 14u;
        uint32_t rx_base = exchange_address(0x1000u);
        if (read_halfword(rx_base + rx_offset) != 0u) {
            uint8_t resolved_address[6];

            rx_base = exchange_address(0x1000u);
            uint32_t entry = read_halfword(rx_base + rx_offset);
            uint32_t index = (uint8_t)((entry - 0xc60u) / 52u);
            uint32_t entry_offset = 52u * index;

            uint32_t address = exchange_address((uint16_t)(0xc78u + entry_offset));
            copy_bytes(resolved_address, (const void *)(uintptr_t)address, 6u);

            uint32_t list_base = exchange_address(0xc60u);
            sync = read_word(sync_slot);
            uint32_t resolved_type = read_halfword(list_base + entry_offset) & 1u;
            if (read_byte(sync + 3u) != resolved_type)
                return 0;
            if (compare_bytes(resolved_address,
                              (const void *)(uintptr_t)(sync + 4u), 6u) != 0)
                return 0;
            if (read_byte(sync + 2u) != sid)
                return 0;

            copy_bytes((void *)(uintptr_t)(sync + 4u), address_words, 6u);
            write_byte(sync + 3u, 1u);
            return 1;
        }
    }

    sync = read_word(sync_slot);
    if (read_byte(sync + 3u) != address_type)
        return 0;
    if (compare_bytes(address_words,
                      (const void *)(uintptr_t)(sync + 4u), 6u) != 0)
        return 0;
    return read_byte(sync + 2u) == sid;
}
