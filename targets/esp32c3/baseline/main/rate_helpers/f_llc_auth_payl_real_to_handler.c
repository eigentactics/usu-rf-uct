/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef const uint8_t *(*config_fn)(void *, uint32_t, uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef void (*notify_fn)(uint32_t);

uint32_t f_llc_auth_payl_real_to_handler(void *arg0, uint32_t arg1,
                                        uint32_t arg2)
{
    uint32_t link_id = arg2 >> 8;
    uint8_t *volatile *slot =
        (uint8_t *volatile *)(void *)(llc_env + 4u * link_id);
    config_fn get_config = (config_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *saved_env = *slot;
    const uint8_t *config = get_config(arg0, arg1, arg2);

    if (link_id >= config[13])
        return 0;

    const uint8_t *current_env = *slot;
    if (current_env == 0 || (current_env[68] & 3u) == 3u)
        return 0;

    if ((*(const uint16_t *)(const void *)(saved_env + 66) & 0x20u) == 0)
        return 0;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    void *payload = alloc(0x1103u, link_id, 87u, 2u);
    void **ip_funcs = r_ip_funcs_p;
    *(uint16_t *)payload = (uint16_t)link_id;
    ((send_fn)ip_funcs[140 / 4])(payload);
    ((notify_fn)r_ip_funcs_p[1552 / 4])(link_id);

    return 0;
}
