/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

uint32_t hci_vs_set_pref_slave_latency_cmd_handler(void *link_arg,
                                                  void *params,
                                                  uint32_t opcode)
{
    typedef const uint8_t *(*platform_fn)(void *, void *, uint32_t);
    typedef void (*set_latency_fn)(void *, uint32_t, uint32_t);
    typedef void (*send_status_fn)(void *, uint32_t, uint32_t);

    const uint8_t *config =
        ((platform_fn)r_plf_funcs_p[56 / 4])(link_arg, params, opcode);
    uintptr_t link = (uintptr_t)link_arg;
    uint32_t status = 12;

    if (link < config[13]) {
        const uint8_t *env;
        memcpy(&env, llc_env + 4 * link, sizeof env);

        if (env != NULL && (env[68] & 3u) != 3u) {
            uint16_t latency;
            memcpy(&latency, (const uint8_t *)params + 2, sizeof latency);
            ((set_latency_fn)r_ip_funcs_p[900 / 4])(link_arg, latency, status);
            status = 0;
        }
    }

    ((send_status_fn)r_ip_funcs_p[1584 / 4])(link_arg, opcode, status);
    return 0;
}
