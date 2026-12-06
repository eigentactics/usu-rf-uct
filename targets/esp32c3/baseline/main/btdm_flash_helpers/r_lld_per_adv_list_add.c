/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uintptr_t r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint32_t r_lld_ral_search(const uint8_t *address, uint32_t address_type);
extern void *p_lld_env;

/* Use a separate C name to keep memcpy as an external call. */
extern void *copy_address(void *dst, const void *src, size_t size)
    __asm__("memcpy");

static inline uint16_t load16(uintptr_t address)
{
    return *(volatile uint16_t *)address;
}

static inline void store16(uintptr_t address, uint16_t value)
{
    *(volatile uint16_t *)address = value;
}

/*
 * Valid address types are 0 and 1; the original assertion path is outside
 * this contract. The return type exposes the value left in RV32 register a0
 * on exit, without assuming that the original C function declared a result.
 */
uintptr_t r_lld_per_adv_list_add(uint32_t index, const uint8_t *address,
                                uint32_t address_type, uint32_t sid)
{
    const uint32_t entry_offset = index << 3;
    uintptr_t base;
    uint16_t control;

    base = r_emi_get_mem_addr_by_offset(0x0c00);
    control = load16(base + entry_offset);
    base = r_emi_get_mem_addr_by_offset(0x0c00);
    store16(base + entry_offset, (uint16_t)(control | 0x8000u));

    base = r_emi_get_mem_addr_by_offset(0x0c00);
    control = load16(base + entry_offset);
    base = r_emi_get_mem_addr_by_offset(0x0c00);
    store16(base + entry_offset,
            (uint16_t)((control & 0xbfffu) | (address_type << 14)));

    base = r_emi_get_mem_addr_by_offset(0x0c00);
    control = load16(base + entry_offset);
    base = r_emi_get_mem_addr_by_offset(0x0c00);
    store16(base + entry_offset, (uint16_t)(control | 1u));

    base = r_emi_get_mem_addr_by_offset((uint16_t)(0x0c02u + entry_offset));
    copy_address((void *)base, address, 6);

    const uintptr_t sid_address =
        (uintptr_t)p_lld_env + (index << 1) + 188u;
    const uint16_t sid_bits = load16(sid_address);
    store16(sid_address, (uint16_t)(sid_bits | (UINT32_C(1) << (sid & 31u))));

    base = r_emi_get_mem_addr_by_offset(0x0c00);
    control = load16(base + entry_offset);
    r_ble_log_internal_x1(0x408800d3u, (index << 16) | control);

    const uint32_t ral_index = r_lld_ral_search(address, address_type);
    if (ral_index > 9u)
        return ral_index;

    const uint32_t ral_offset = ral_index * 52u;
    base = r_emi_get_mem_addr_by_offset(0x0c60);
    control = load16(base + ral_offset);
    base = r_emi_get_mem_addr_by_offset(0x0c60);
    store16(base + ral_offset, (uint16_t)(control | 0x1000u));
    return base;
}
