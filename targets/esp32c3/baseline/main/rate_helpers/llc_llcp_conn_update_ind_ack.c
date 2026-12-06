/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t lld_con_llcp_proc_type_get(uint32_t);

uint32_t llc_llcp_conn_update_ind_ack(uint32_t link_id)
{
    uint32_t proc_type = lld_con_llcp_proc_type_get(link_id);

    if (proc_type != 1u)
        return proc_type;

    return ((uint32_t (*)(uint32_t))r_ip_funcs_p[501])(link_id);
}
