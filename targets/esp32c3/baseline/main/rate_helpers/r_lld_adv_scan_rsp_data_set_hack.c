/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t lld_adv_env[];
extern void **r_plf_funcs_p;

extern uint32_t r_lld_adv_scan_rsp_data_set(uint32_t, uint32_t, uint32_t,
                                           uint32_t, uint32_t);

typedef uint32_t __attribute__((__may_alias__)) raw_u32;
typedef uint16_t __attribute__((__may_alias__)) raw_u16;
typedef uint32_t (*plf_addr_fn)(uint32_t);

__attribute__((__section__(C3_BTDM_SECTION(".iram1.10", ".text.r_lld_adv_scan_rsp_data_set_hack"))))
uint32_t r_lld_adv_scan_rsp_data_set_hack(uint32_t a0, uint32_t a1,
                                         uint32_t a2, uint32_t a3,
                                         uint32_t a4)
{
    uint32_t env_slot = (uint32_t)(uintptr_t)lld_adv_env + (a0 << 2);
    uint32_t env = *(const volatile raw_u32 *)(uintptr_t)env_slot;

    plf_addr_fn get_addr = (plf_addr_fn)(uintptr_t)r_plf_funcs_p[47];
    uint32_t base = get_addr(0x1400u);
    uint32_t entry = base + (9u * a0 + 1u) * 14u + 4u;
    uint16_t previous = *(const volatile raw_u16 *)(uintptr_t)entry;

    uint32_t result = r_lld_adv_scan_rsp_data_set(a0, a1, a2, a3, a4);

    const volatile raw_u16 *flags =
        (const volatile raw_u16 *)(uintptr_t)(env + 116u);
    volatile raw_u16 *pending =
        (volatile raw_u16 *)(uintptr_t)(env + 128u);

    if ((*flags & 0x10u) != 0u && a3 != 0u && previous != 0u &&
        *pending == previous) {
        *pending = 0;
    }

    return result;
}
