/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*entry_fn)(uint32_t, uint32_t);
typedef uint32_t (*exit_fn)(uint32_t);
typedef uint32_t (*diagnostic_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_adv_duration_update(uint32_t index, uint32_t duration)
{
    uint32_t a0 = ((entry_fn)r_osi_funcs_p[5])(index, duration);
    uint32_t slot = (uint32_t)(uintptr_t)lld_adv_env + (index << 2);
    uint32_t env = *(const alias_u32 *)(uintptr_t)slot;

    if (env == 0) {
        a0 = ((diagnostic_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 0xe87);
    } else {
        uint16_t flags = *(const alias_u16 *)(uintptr_t)(env + 116u);
        uint32_t deadline;

        if ((flags & 8u) != 0) {
            uint32_t base = *(const alias_u32 *)(uintptr_t)(env + 4u);
            deadline = (base + 4096u) & UINT32_C(0x0fffffff);
        } else if (duration != 0) {
            uint32_t base = *(const alias_u32 *)(uintptr_t)(env + 4u);
            deadline = (base + (duration << 5)) & UINT32_C(0x0fffffff);
        } else {
            deadline = UINT32_MAX;
        }

        *(alias_u32 *)(uintptr_t)(env + 88u) = deadline;
    }

    return ((exit_fn)r_osi_funcs_p[6])(a0);
}
