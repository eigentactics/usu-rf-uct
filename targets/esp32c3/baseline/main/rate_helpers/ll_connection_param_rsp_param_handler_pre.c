/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*proc_id_fn)(void *, uint32_t);
typedef void *(*proc_get_fn)(void *, uint32_t);
typedef uint16_t halfword_t __attribute__((__may_alias__));

uint32_t ll_connection_param_rsp_param_handler_pre(void *context, void *params)
{
    proc_id_fn proc_id = (proc_id_fn)r_ip_funcs_p[414];

    if (proc_id(context, 0) == 5u) {
        proc_get_fn proc_get = (proc_get_fn)r_ip_funcs_p[413];
        unsigned char *dst = proc_get(context, 0);
        const unsigned char *src = params;
        uint16_t value;

        value = *(const volatile halfword_t *)(src + 12);
        *(volatile halfword_t *)(dst + 20) = value;
        value = *(const volatile halfword_t *)(src + 14);
        *(volatile halfword_t *)(dst + 22) = value;
    }

    return 0;
}
