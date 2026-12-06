/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint8_t lc_mem_addr[];
extern uint8_t bb_mem_addr[];
extern uint8_t bb_agc_mem_addr[];
extern void btdm_deep_sleep_mem_deinit(void);

typedef void *(*btdm_alloc_fn)(size_t);
typedef uint32_t btdm_addr_word __attribute__((__may_alias__));

static uint32_t btdm_alloc_sleep_buffer(uint8_t *slot, size_t size)
{
    btdm_alloc_fn alloc = (btdm_alloc_fn)r_osi_funcs_p[224 / sizeof(void *)];
    uint32_t addr = (uint32_t)(uintptr_t)alloc(size);

    *(btdm_addr_word *)slot = addr;
    return addr;
}

uint32_t btdm_deep_sleep_mem_init(void)
{
    if (btdm_alloc_sleep_buffer(lc_mem_addr, 1100) == 0 ||
        btdm_alloc_sleep_buffer(bb_mem_addr, 300) == 0 ||
        btdm_alloc_sleep_buffer(bb_agc_mem_addr, 180) == 0) {
        btdm_deep_sleep_mem_deinit();
        return 0;
    }

    return 1;
}
