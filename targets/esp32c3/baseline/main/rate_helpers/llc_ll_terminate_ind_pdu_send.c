/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llcp_send_fn)(uint8_t, uint8_t *, void *);

uint32_t llc_ll_terminate_ind_pdu_send(uint32_t link_id, uint32_t reason)
{
    _Alignas(4) uint8_t pdu[2] = { 0x02, (uint8_t)reason };
    void **table = r_ip_funcs_p;
    llcp_send_fn send = (llcp_send_fn)table[365];
    void *callback = table[349];

    return send((uint8_t)link_id, pdu, callback);
}
