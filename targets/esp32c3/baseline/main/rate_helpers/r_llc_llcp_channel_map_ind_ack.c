/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lld_con_llcp_proc_type_get(uint32_t);
extern void **r_ip_funcs_p;

uint32_t r_llc_llcp_channel_map_ind_ack(uint32_t link_id)
{
    uint32_t proc_type = lld_con_llcp_proc_type_get(link_id);

    if (proc_type != 2u)
        return proc_type;

    typedef uint32_t (*ack_fn_t)(uint32_t);
    ack_fn_t ack = (ack_fn_t)r_ip_funcs_p[2004u / sizeof(void *)];
    return ack(link_id);
}
