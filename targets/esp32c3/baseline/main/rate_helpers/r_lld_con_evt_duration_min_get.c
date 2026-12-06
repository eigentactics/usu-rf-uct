/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;

typedef void (*osi_hook_t)(void);
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_con_evt_duration_min_get(uint32_t link_id)
{
    const uint32_t slot_offset = link_id << 2;

    ((osi_hook_t)r_osi_funcs_p[5])();

    const uintptr_t slot = (uintptr_t)lld_con_env + slot_offset;
    const uint32_t env = *(const alias_u32 *)slot;
    const uint32_t duration =
        env != 0 ? *(const alias_u32 *)((uintptr_t)env + 92u) : 0u;

    ((osi_hook_t)r_osi_funcs_p[6])();

    return duration;
}
