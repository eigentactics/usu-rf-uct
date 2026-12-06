/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_rpa_res_list[130];
extern void **r_plf_funcs_p;

/* Preserve the actual external call and its return value. */
extern void *res_list_memset(void *, int, size_t) __asm__("memset");

typedef uintptr_t (*exchange_mem_addr_fn)(uint32_t);

uint32_t r_lld_res_list_clear_hack(void)
{
    enum {
        ADDR_SLOT = 188 / 4,
        ENTRY_COUNT = 10,
        HW_ENTRY_SIZE = 52,
        SW_ENTRY_SIZE = 13
    };
    void *result;

    for (uint32_t i = 0; i < ENTRY_COUNT; ++i) {
        uintptr_t offset = i * HW_ENTRY_SIZE;
        exchange_mem_addr_fn addr =
            (exchange_mem_addr_fn)r_plf_funcs_p[ADDR_SLOT];
        uintptr_t read_base = addr(0x0c60u);
        void **table = r_plf_funcs_p;
        uint16_t value = *(volatile uint16_t *)(read_base + offset);

        addr = (exchange_mem_addr_fn)table[ADDR_SLOT];
        uintptr_t write_base = addr(0x0c60u);
        *(volatile uint16_t *)(write_base + offset) =
            (uint16_t)(value & 0x7fffu);

        result = res_list_memset(lld_rpa_res_list + i * SW_ENTRY_SIZE,
                                 0, SW_ENTRY_SIZE);
    }

    return (uint32_t)(uintptr_t)result;
}
