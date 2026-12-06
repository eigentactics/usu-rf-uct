/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llcp_send_fn)(uint32_t, uint8_t *, uint32_t);

uint32_t llc_ll_pause_enc_rsp_pdu_send(uint32_t link_id, uint32_t tx_arg)
{
    _Alignas(4) uint8_t opcode = 0x0b;
    llcp_send_fn send = (llcp_send_fn)(uintptr_t)r_ip_funcs_p[1460u / 4u];
    return send(link_id, &opcode, tx_arg);
}
