/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_llc_loc_phy_upd_proc_err_cb(void *link, uint32_t error_type,
                                     void *error_data)
{
    const uint8_t *data = error_data;
    const uint32_t link_id = (uint32_t)(uintptr_t)link;
    uint32_t status;

    switch (error_type) {
    case 0:
        status = data[0];
        break;
    case 1:
        if (data[1] != 0x16)
            return link_id;
        status = 0x19;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] != 0x16)
            return link_id;
        status = data[2];
        break;
    default:
        return link_id;
    }

    if (status == 0)
        return link_id;

    if (status == 0x19 || status == 0x1a) {
        typedef const uint8_t *(*plf_fn)(void *, uint32_t, uint32_t);
        const uint8_t *config =
            ((plf_fn)r_plf_funcs_p[56 / 4])(link, error_type, status);

        if (link_id < config[13]) {
            uint8_t *env;
            memcpy(&env, llc_env + 4u * link_id, sizeof env);
            if (env != 0)
                env[49] &= 0xfeu;
        }
    }

    typedef uint32_t (*ip_fn)(void *, uint32_t, uint32_t);
    return ((ip_fn)r_ip_funcs_p[1608 / 4])(link, 0, status);
}
