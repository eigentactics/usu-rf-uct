/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

static const uint8_t *load_llc_env(uint32_t link)
{
    const uint8_t *env;
    __builtin_memcpy(&env, llc_env + 4u * link, sizeof env);
    return env;
}

uint32_t f_llc_op_encrypt_ind_handler(void *arg, uint32_t operation,
                                      uint32_t destination)
{
    typedef const uint8_t *(*get_config_fn)(void *, uint32_t, uint32_t);
    typedef uint32_t (*query_fn)(uint32_t, uint32_t);
    typedef void (*action_fn)(uint32_t, uint32_t, uint32_t);

    const uint32_t link = destination >> 8;
    const uint8_t *config =
        ((get_config_fn)r_plf_funcs_p[56 / 4])(arg, operation, destination);

    if (link < config[13]) {
        const uint8_t *env = load_llc_env(link);

        if (env != 0 && (env[68] & 3u) != 3u) {
            if (((query_fn)r_ip_funcs_p[1656 / 4])(link, 0) != 0)
                return 2;

            ((action_fn)r_ip_funcs_p[1660 / 4])(link, 0, operation);
            ((action_fn)r_ip_funcs_p[1428 / 4])(link, 0, 0);
            return 1;
        }
    }

    const uint8_t *env = load_llc_env(link);
    ((action_fn)r_ip_funcs_p[1404 / 4])(link, env[70], 0);
    return 0;
}
