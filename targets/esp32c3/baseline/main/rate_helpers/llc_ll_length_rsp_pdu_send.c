/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

struct ll_length_rsp_pdu {
    uint8_t opcode;
    uint16_t max_rx_octets;
    uint16_t max_rx_time;
    uint16_t max_tx_octets;
    uint16_t max_tx_time;
};

typedef uint32_t (*llcp_send_fn)(uint32_t, struct ll_length_rsp_pdu *, uint32_t);

uint32_t llc_ll_length_rsp_pdu_send(uint32_t link_id,
                                   uint32_t max_tx_time,
                                   uint32_t max_tx_octets,
                                   uint32_t max_rx_time,
                                   uint32_t max_rx_octets)
{
    struct ll_length_rsp_pdu pdu;
    pdu.opcode = 0x15;
    pdu.max_rx_octets = (uint16_t)max_rx_octets;
    pdu.max_rx_time = (uint16_t)max_rx_time;
    pdu.max_tx_octets = (uint16_t)max_tx_octets;
    pdu.max_tx_time = (uint16_t)max_tx_time;

    llcp_send_fn send = (llcp_send_fn)r_ip_funcs_p[1460 / 4];
    return send(link_id, &pdu, 0);
}
