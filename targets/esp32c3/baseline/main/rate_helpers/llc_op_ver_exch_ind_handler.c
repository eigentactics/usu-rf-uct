/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

static uint8_t *llc_env_for_link(uint32_t link)
{
    const uint8_t *slot = llc_env + 4u * link;
    uint32_t address = (uint32_t)slot[0]
                     | ((uint32_t)slot[1] << 8)
                     | ((uint32_t)slot[2] << 16)
                     | ((uint32_t)slot[3] << 24);
    return (uint8_t *)(uintptr_t)address;
}

uint32_t llc_op_ver_exch_ind_handler(void *arg0, void *indication, uint32_t src_id)
{
    typedef const uint8_t *(*config_fn)(void *, void *, uint32_t);
    typedef void (*notify_fn)(uint32_t, uint32_t, void *);
    typedef uint32_t (*proc_get_fn)(uint32_t, uint32_t);
    typedef void (*proc_set_fn)(uint32_t, uint32_t, void *);
    typedef void (*proc_start_fn)(uint32_t, uint32_t);

    uint32_t link = src_id >> 8;
    const uint8_t *config =
        ((config_fn)r_plf_funcs_p[56 / 4])(arg0, indication, src_id);
    uint8_t *env;

    if (link < config[13] &&
        (env = llc_env_for_link(link)) != 0 &&
        (env[68] & 3u) != 3u) {
        if (((proc_get_fn)r_ip_funcs_p[1656 / 4])(link, 0) != 0)
            return 2;

        ((proc_set_fn)r_ip_funcs_p[1660 / 4])(link, 0, indication);
        ((proc_start_fn)r_ip_funcs_p[1576 / 4])(link, 0);
        return 1;
    }

    if (((const uint8_t *)indication)[8] != 0) {
        env = llc_env_for_link(link);
        ((notify_fn)r_ip_funcs_p[1572 / 4])(link, env[70], env + 56);
    }

    return 0;
}
