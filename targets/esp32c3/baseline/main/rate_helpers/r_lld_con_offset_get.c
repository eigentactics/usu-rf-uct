/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef void (*osi_hook_t)(uint32_t);
typedef void (*plf_check_t)(uint32_t, const char *, uint32_t);
typedef void (*plf_missing_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_con_offset_get(uint32_t link_id)
{
    ((osi_hook_t)r_osi_funcs_p[5])(link_id);

    uintptr_t slot = (uintptr_t)lld_con_env + (link_id << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;
    uint32_t result;

    if (env == 0) {
        ((plf_missing_t)r_plf_funcs_p[3])(link_id, 0, "lld_con.c", 0x126fu);
        result = 0;
    } else {
        uint32_t flags = *(const volatile alias_u16 *)(env + 132u);
        uint32_t time = *(const volatile alias_u32 *)
            (env + ((flags & 1u) ? 84u : 72u));
        uint32_t interval = *(const volatile alias_u32 *)(env + 100u) >> 1;
        uint32_t half_time = time >> 1;

        if (interval == 0) {
            ((plf_check_t)r_plf_funcs_p[2])(0, "lld_con.c", 148u);
            /* RV32 REMU returns the dividend when the divisor is zero. */
            result = (uint16_t)half_time;
        } else {
            result = (uint16_t)(half_time % interval);
        }
    }

    ((osi_hook_t)r_osi_funcs_p[6])(result);
    return result;
}
