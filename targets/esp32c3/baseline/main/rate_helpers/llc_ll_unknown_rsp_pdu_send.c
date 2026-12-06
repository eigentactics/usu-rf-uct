/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llcp_send_fn)(uint32_t, uint8_t *, uint32_t);

uint32_t llc_ll_unknown_rsp_pdu_send(uint32_t link_id, uint32_t unknown_opcode)
{
    uint8_t pdu[2] = { 0x07, (uint8_t)unknown_opcode };
    llcp_send_fn send = (llcp_send_fn)r_ip_funcs_p[1460u / 4u];

    return send(link_id, pdu, 0u);
}
