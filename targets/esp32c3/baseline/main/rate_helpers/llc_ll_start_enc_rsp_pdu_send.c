/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llc_pdu_send_fn)(uint32_t, uint8_t *, uint32_t);

uint32_t llc_ll_start_enc_rsp_pdu_send(uint32_t arg0, uint32_t arg1)
{
    uint8_t pdu = 0x06;
    llc_pdu_send_fn send = (llc_pdu_send_fn)r_ip_funcs_p[365];

    return send(arg0, &pdu, arg1);
}
