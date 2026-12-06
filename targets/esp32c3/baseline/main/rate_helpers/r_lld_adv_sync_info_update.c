/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_lld_adv_sync_info_update(uint32_t adv_id, uint32_t sync_flag,
                                   uint32_t sync_info)
{
    typedef uint32_t (*entry_fn)(uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*exit_fn)(uint32_t);
    typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

    uint32_t a0 = ((entry_fn)r_osi_funcs_p[5])(adv_id, sync_flag, sync_info);

    uintptr_t slot = (uintptr_t)lld_adv_env + (adv_id << 2);
    uintptr_t env = *(const volatile uint32_t *)slot;

    if (env != 0) {
        *(volatile uint8_t *)(env + 136u) = (uint8_t)sync_flag;
        *(volatile uint32_t *)(env + 104u) = sync_info;
        *(volatile uint8_t *)(env + 148u) = 1u;
    } else {
        a0 = ((assert_fn)r_plf_funcs_p[2])(0u, "lld_adv.c", 3806u);
    }

    /* The final jump forwards the a0 left by the preceding call. */
    return ((exit_fn)r_osi_funcs_p[6])(a0);
}
