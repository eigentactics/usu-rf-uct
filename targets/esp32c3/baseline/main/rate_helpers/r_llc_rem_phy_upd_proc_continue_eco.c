/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern uint32_t r_llc_rem_phy_upd_proc_continue(uint32_t, uint32_t, uint32_t);

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef void *(*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*proc_state_get_fn)(void *);
typedef void (*phy_pair_fn)(uint8_t *, uint8_t *);

uint32_t r_llc_rem_phy_upd_proc_continue_eco(uint32_t link_id,
                                            uint32_t arg1,
                                            uint32_t arg2)
{
    uintptr_t slot = (uintptr_t)llc_env + (link_id << 2);
    uintptr_t env = *(const env_word_t *)slot;

    void *proc = ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 1);
    uint32_t state = ((proc_state_get_fn)r_ip_funcs_p[1664 / 4])(proc);

    if (state == 5) {
        ((phy_pair_fn)r_ip_funcs_p[2360 / 4])(
            (uint8_t *)(env + 38), (uint8_t *)(env + 39));
    }

    return r_llc_rem_phy_upd_proc_continue(link_id, arg1, arg2);
}
