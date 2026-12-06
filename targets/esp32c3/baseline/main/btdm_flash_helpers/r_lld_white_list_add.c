/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uintptr_t r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint8_t r_lld_ral_search(const uint8_t *address, uint8_t address_type);

/* Keep the external call even when the compiler can inline a six-byte copy. */
extern void *white_list_memcpy(void *dst, const void *src, size_t n)
    __asm__("memcpy");

static inline volatile uint16_t *entry_control(uint16_t base, uint32_t delta)
{
    return (volatile uint16_t *)(r_emi_get_mem_addr_by_offset(base) + delta);
}

void r_lld_white_list_add(uint8_t index, const uint8_t *address,
                          uint8_t address_type)
{
    if (address_type == UINT8_C(0xff)) {
        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);
        uint32_t value = *reg;
        *reg = value & ~UINT32_C(0x400);
        value = *reg;
        r_ble_log_internal_x1(UINT32_C(0x408800d0), value);
        return;
    }

    const uint16_t wl_base = UINT16_C(0x0c00);
    const uint32_t wl_delta = (uint32_t)index << 3;
    uint16_t control = *entry_control(wl_base, wl_delta);
    *entry_control(wl_base, wl_delta) = (uint16_t)(control | 0x8000u);

    /* The original assertion is unreachable for valid types 0 and 1. */
    control = *entry_control(wl_base, wl_delta);
    *entry_control(wl_base, wl_delta) =
        (uint16_t)((control & 0xbfffu) | ((uint32_t)address_type << 14));

    control = *entry_control(wl_base, wl_delta);
    *entry_control(wl_base, wl_delta) = (uint16_t)(control | 0x0002u);

    uintptr_t dst =
        r_emi_get_mem_addr_by_offset((uint16_t)(wl_base + wl_delta + 2u));
    white_list_memcpy((void *)dst, address, 6u);

    control = *entry_control(wl_base, wl_delta);
    r_ble_log_internal_x1(UINT32_C(0x408800cf),
                          ((uint32_t)index << 16) | control);

    uint8_t ral_index = r_lld_ral_search(address, address_type);
    if (ral_index <= 9u) {
        const uint16_t ral_base = UINT16_C(0x0c60);
        const uint32_t ral_delta = (uint32_t)ral_index * 52u;
        control = *entry_control(ral_base, ral_delta);
        *entry_control(ral_base, ral_delta) = (uint16_t)(control | 0x2000u);
    }
}
