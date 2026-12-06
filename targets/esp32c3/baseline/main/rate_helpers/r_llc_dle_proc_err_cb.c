/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_llc_dle_proc_err_cb(void *link, uint32_t event, void *data)
{
    typedef const uint8_t *(*config_get_fn)(void);
    typedef uint32_t (*continue_fn)(void *, uint32_t);

    const uint8_t *p = data;
    const uint32_t link_id = (uint32_t)(uintptr_t)link;
    uint32_t status;

    switch (event) {
    case 0:
        status = p[0];
        break;
    case 1:
        if (p[1] != 20)
            return link_id;
        status = 25;
        break;
    case 2:
        status = p[1];
        break;
    case 3:
        if (p[1] != 20)
            return link_id;
        status = p[2];
        break;
    default:
        return link_id;
    }

    if (status == 0)
        return link_id;

    if (status == 25 || status == 26) {
        const uint8_t *config = ((config_get_fn)r_plf_funcs_p[56 / 4])();

        if (link_id < config[13]) {
            const uint8_t *slot = llc_env + 4u * link_id;
            uint32_t address = (uint32_t)slot[0]
                             | ((uint32_t)slot[1] << 8)
                             | ((uint32_t)slot[2] << 16)
                             | ((uint32_t)slot[3] << 24);

            if (address != 0) {
                uint8_t *env = (uint8_t *)(uintptr_t)address;
                env[48] &= 0xdfu;
            }
        }
    }

    return ((continue_fn)r_ip_funcs_p[1492 / 4])(link, status);
}
