/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;

typedef uint32_t llc_word_t __attribute__((__may_alias__));
typedef void (*llc_proc_check_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t proc_type)
{
    uint32_t env_slot = (uint32_t)(uintptr_t)llc_env + (link_id << 2);
    uint32_t env = *(const volatile llc_word_t *)(uintptr_t)env_slot;

    if (proc_type > 1u) {
        llc_proc_check_fn check = (llc_proc_check_fn)r_plf_funcs_p[3];
        check(link_id, proc_type, "llc.c", 513u);
    }

    uint32_t proc_slot = env + (proc_type << 2);
    uint32_t proc = *(const volatile llc_word_t *)(uintptr_t)proc_slot;

    if (proc == 0u)
        return 0u;

    return *(const volatile uint8_t *)(uintptr_t)(proc + 4u);
}
