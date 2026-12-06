/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

/* Kernel message handler (msgid, param, dest_id, src_id): retail tail-calls the
   slot routine with entry a0..a3 unchanged. */
uint32_t lld_llcp_rx_ind_handler_wrapper(uint32_t msgid, const void *param, uint32_t dest_id,
                                         uint32_t src_id)
{
    typedef uint32_t (*handler_t)(uint32_t, const void *, uint32_t, uint32_t);
    return ((handler_t)r_ip_funcs_p[1872 / sizeof(void *)])(msgid, param, dest_id, src_id);
}
