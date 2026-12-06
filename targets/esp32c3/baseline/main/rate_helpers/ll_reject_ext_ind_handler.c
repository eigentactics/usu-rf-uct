/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef void (*ll_reject_dispatch_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t ll_reject_ext_ind_handler(uint32_t link_id, uint32_t indication)
{
    enum { dispatch_slot = 1648 / 4 };

    ((ll_reject_dispatch_fn)r_ip_funcs_p[dispatch_slot])(
        link_id, 0u, 3u, indication);
    ((ll_reject_dispatch_fn)r_ip_funcs_p[dispatch_slot])(
        link_id, 1u, 3u, indication);

    return 0u;
}
