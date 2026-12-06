/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*get_proc_id_fn)(uint32_t, uint32_t);
typedef void (*continue_proc_fn)(uint32_t, uint32_t, uint32_t);

uint32_t f_lld_phy_upd_cfm_handler(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    const uint32_t link_id = arg2 >> 8;

    (void)arg0;
    (void)arg1;

    if (((get_proc_id_fn)r_ip_funcs_p[414])(link_id, 0u) == 9u) {
        ((continue_proc_fn)r_ip_funcs_p[402])(link_id, 4u, 0u);
    } else if (((get_proc_id_fn)r_ip_funcs_p[414])(link_id, 1u) == 9u) {
        ((continue_proc_fn)r_ip_funcs_p[404])(link_id, 7u, 0u);
    }

    return 0u;
}
