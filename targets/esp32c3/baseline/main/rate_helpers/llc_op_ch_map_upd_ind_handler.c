/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *env_slot_t __attribute__((__may_alias__));
typedef uint16_t env_halfword_t __attribute__((__may_alias__));

typedef const uint8_t *(*platform_fn_t)(void *, uint32_t, uint32_t);
typedef uintptr_t (*proc_get_fn_t)(uint32_t, uint32_t);
typedef void (*proc_register_fn_t)(uint32_t, uint32_t, uint32_t);
typedef void (*proc_continue_fn_t)(uint32_t, uint32_t, uint32_t);

uint32_t llc_op_ch_map_upd_ind_handler(void *arg0, uint32_t arg1,
                                      uint32_t arg2)
{
    uint32_t link_id = arg2 >> 8;
    env_slot_t volatile *slot =
        (env_slot_t volatile *)(llc_env + 4u * link_id);
    platform_fn_t platform = (platform_fn_t)r_plf_funcs_p[56u / 4u];
    uint8_t *saved_env = *slot;
    const uint8_t *config = platform(arg0, arg1, arg2);

    if (link_id >= config[13])
        return 0;

    const uint8_t *current_env = *slot;
    if (current_env == 0 || (current_env[68] & 3u) == 3u)
        return 0;

    proc_get_fn_t proc_get = (proc_get_fn_t)r_ip_funcs_p[1656u / 4u];
    if (proc_get(link_id, 0) != 0)
        return 2;

    if ((*(const env_halfword_t *)(saved_env + 66) & 0x10u) != 0)
        return 2;

    proc_register_fn_t proc_register =
        (proc_register_fn_t)r_ip_funcs_p[1660u / 4u];
    proc_register(link_id, 0, arg1);

    proc_continue_fn_t proc_continue =
        (proc_continue_fn_t)r_ip_funcs_p[1564u / 4u];
    proc_continue(link_id, 0, 0);

    return 1;
}
