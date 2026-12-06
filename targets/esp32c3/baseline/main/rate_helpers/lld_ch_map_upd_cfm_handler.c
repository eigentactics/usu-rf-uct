/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*proc_id_get_fn)(uint32_t, uint32_t);
typedef void (*proc_continue_fn)(uint32_t, uint32_t, uint32_t);

uint32_t lld_ch_map_upd_cfm_handler(uint32_t arg0, uint32_t arg1,
                                   uint32_t src_id)
{
    const uint32_t link_id = src_id >> 8;

    (void)arg0;
    (void)arg1;

    if (((proc_id_get_fn)r_ip_funcs_p[414])(link_id, 0u) == 6u) {
        ((proc_continue_fn)r_ip_funcs_p[391])(link_id, 1u, 0u);
    } else if (((proc_id_get_fn)r_ip_funcs_p[414])(link_id, 1u) == 6u) {
        ((proc_continue_fn)r_ip_funcs_p[392])(link_id, 4u, 0u);
    }

    return 0u;
}
