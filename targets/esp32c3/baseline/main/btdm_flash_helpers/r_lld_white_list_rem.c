/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uintptr_t r_ble_log_internal_x0(uint32_t event);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint32_t r_lld_ral_search(const void *address, uint32_t address_type);

uintptr_t r_lld_white_list_rem(uint32_t index, const void *address,
                               uint32_t address_type)
{
    if (address_type == 255u) {
        volatile uint32_t *const reg =
            (volatile uint32_t *)(uintptr_t)0x60031000u;
        uint32_t value = *reg;
        *reg = value | 0x400u;
        return r_ble_log_internal_x0(0x408800d2u);
    }

    const uint32_t entry_offset = index << 3;
    uintptr_t base = r_emi_get_mem_addr_by_offset(0xc00u);
    uint16_t flags = *(volatile uint16_t *)(base + entry_offset);

    base = r_emi_get_mem_addr_by_offset(0xc00u);
    *(volatile uint16_t *)(base + entry_offset) =
        (uint16_t)(flags & 0xfffdu);

    base = r_emi_get_mem_addr_by_offset(0xc00u);
    flags = *(volatile uint16_t *)(base + entry_offset);
    if ((flags & 1u) == 0u) {
        base = r_emi_get_mem_addr_by_offset(0xc00u);
        flags = *(volatile uint16_t *)(base + entry_offset);

        base = r_emi_get_mem_addr_by_offset(0xc00u);
        *(volatile uint16_t *)(base + entry_offset) =
            (uint16_t)(flags & 0x7fffu);
    }

    base = r_emi_get_mem_addr_by_offset(0xc00u);
    flags = *(volatile uint16_t *)(base + entry_offset);
    r_ble_log_internal_x1(0x408800d1u, (index << 16) | (uint32_t)flags);

    const uint32_t ral_index = r_lld_ral_search(address, address_type);
    if (ral_index > 9u)
        return ral_index;

    base = r_emi_get_mem_addr_by_offset(0xc60u);
    const uint32_t ral_offset = ral_index * 52u;
    flags = *(volatile uint16_t *)(base + ral_offset);

    base = r_emi_get_mem_addr_by_offset(0xc60u);
    *(volatile uint16_t *)(base + ral_offset) =
        (uint16_t)(flags & 0xdfffu);
    return base;
}
