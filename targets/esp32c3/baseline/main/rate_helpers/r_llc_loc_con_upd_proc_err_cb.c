/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint16_t env_halfword_t __attribute__((__may_alias__));

typedef const uint8_t *(*platform_fn_t)(void *, uint32_t, uint32_t);
typedef uint32_t (*continue_fn_t)(void *, uint32_t, uint32_t);

uint32_t r_llc_loc_con_upd_proc_err_cb(void *link, uint32_t event, void *data)
{
    const uint32_t link_id = (uint32_t)(uintptr_t)link;
    const volatile env_word_t *const env_slot =
        (const volatile env_word_t *)(const void *)(llc_env + (link_id << 2));
    const uint8_t *const env = (const uint8_t *)(uintptr_t)*env_slot;
    uint32_t state =
        3u - (*(const volatile env_halfword_t *)(const void *)(env + 66) & 1u);
    const uint8_t *const payload = (const uint8_t *)data;
    uint32_t status;

    switch (event) {
    case 0:
        status = payload[0];
        state = 6;
        break;
    case 1:
        if (payload[1] != 15)
            return link_id;
        status = 26;
        break;
    case 2:
        status = payload[1];
        break;
    case 3:
        if (payload[1] != 15)
            return link_id;
        status = payload[2];
        break;
    default:
        return link_id;
    }

    if (status == 0)
        return link_id;

    if (status == 25 || status == 26) {
        platform_fn_t platform =
            (platform_fn_t)(uintptr_t)r_plf_funcs_p[56 / 4];
        const uint8_t *config = platform(link, event, status);

        if (link_id < config[13]) {
            volatile uint8_t *current_env =
                (volatile uint8_t *)(uintptr_t)*env_slot;
            if (current_env != 0)
                current_env[48] = (uint8_t)(current_env[48] & 0xfdu);
        }
    }

    continue_fn_t continue_proc =
        (continue_fn_t)(uintptr_t)r_ip_funcs_p[1524 / 4];
    return continue_proc(link, state, status);
}
