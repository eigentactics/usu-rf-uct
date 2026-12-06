/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*plf_callback)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_proc_get(uint32_t link_id, uint32_t proc_type)
{
    uintptr_t env_slot = (uintptr_t)llc_env + (link_id << 2);
    uint32_t env = *(const volatile alias_u32 *)env_slot;

    if (proc_type > 1u) {
        plf_callback callback = (plf_callback)r_plf_funcs_p[3];
        callback(link_id, proc_type, "llc.c", 540u);
    }

    if (env == 0u)
        return 0u;

    uintptr_t proc_slot = (uintptr_t)env + (proc_type << 2);
    return *(const volatile alias_u32 *)proc_slot;
}
