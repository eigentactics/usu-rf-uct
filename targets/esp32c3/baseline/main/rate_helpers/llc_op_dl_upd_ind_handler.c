/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

static inline const uint8_t *llc_dl_env_at(uint32_t link_id)
{
    const uint8_t *env;
    __builtin_memcpy(&env, llc_env + 4u * link_id, sizeof env);
    return env;
}

uint32_t llc_op_dl_upd_ind_handler(void *msg_id, void *param, uint32_t dest_id)
{
    typedef const uint8_t *(*get_config_fn)(void *, void *, uint32_t);
    typedef uint32_t (*get_proc_fn)(uint32_t, uint32_t);
    typedef void (*register_proc_fn)(uint32_t, uint32_t, void *);
    typedef void (*continue_proc_fn)(uint32_t, uint32_t);
    typedef void (*notify_fn)(uint32_t, uint32_t, uint32_t,
                              uint32_t, uint32_t, uint32_t);

    const uint32_t link_id = dest_id >> 8;
    const uint8_t *config =
        ((get_config_fn)r_plf_funcs_p[56u / 4u])(msg_id, param, dest_id);

    if (link_id < config[13]) {
        const uint8_t *env = llc_dl_env_at(link_id);

        if (env != 0 && (env[68] & 3u) != 3u) {
            if (((get_proc_fn)r_ip_funcs_p[1656u / 4u])(link_id, 0) != 0)
                return 2;

            ((register_proc_fn)r_ip_funcs_p[1660u / 4u])(link_id, 0, param);
            ((continue_proc_fn)r_ip_funcs_p[1492u / 4u])(link_id, 0);
            return 1;
        }
    }

    if (((const uint8_t *)param)[16] != 0) {
        const uint8_t *env = llc_dl_env_at(link_id);
        ((notify_fn)r_ip_funcs_p[1488u / 4u])(link_id, env[70], 0, 0, 0, 0);
    }

    return 0;
}
