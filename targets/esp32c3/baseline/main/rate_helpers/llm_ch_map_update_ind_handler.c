/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef void *alias_ptr __attribute__((__may_alias__));

typedef const uint8_t *(*platform_fn)(void *, uint32_t, uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_fn)(void *, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t llm_ch_map_update_ind_handler(void *arg0, uint32_t arg1,
                                      uint32_t arg2)
{
    const uint32_t link_id = arg2 >> 8;
    const uint8_t *config =
        ((platform_fn)r_plf_funcs_p[56 / 4])(arg0, arg1, arg2);

    if (link_id >= config[13])
        return 0;

    uint8_t *env = *(alias_ptr *)(llc_env + 4u * link_id);
    if (env == 0 || (env[68] & 3u) == 3u)
        return 0;

    alias_u16 *flags = (alias_u16 *)(env + 66);
    if ((*flags & 0x0100u) != 0)
        return 0;

    uint8_t *msg =
        ((alloc_fn)r_modules_funcs_p[200 / 4])(269u, arg2, arg2, 16u);
    msg[4] = 6u;
    ((init_fn)r_ip_funcs_p[1668 / 4])(msg, link_id, 0u);
    *(alias_ptr *)msg = r_ip_funcs_p[1560 / 4];
    ((send_fn)r_modules_funcs_p[224 / 4])(msg);

    *flags = (uint16_t)(*flags | 0x0100u);
    return 0;
}
