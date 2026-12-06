/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t llc_ll_length_req_pdu_send(uint32_t link_id,
                                   uint32_t tx_time,
                                   uint32_t tx_octets,
                                   uint32_t rx_time,
                                   uint32_t rx_octets)
{
    typedef uint32_t (*pdu_send_fn)(uint32_t, void *, uint32_t);

    _Alignas(4) struct {
        uint8_t opcode;
        uint16_t max_rx_octets;
        uint16_t max_rx_time;
        uint16_t max_tx_octets;
        uint16_t max_tx_time;
    } pdu;

    pdu.opcode = 0x14;
    pdu.max_tx_octets = (uint16_t)tx_octets;
    pdu_send_fn send = (pdu_send_fn)r_ip_funcs_p[365];
    pdu.max_tx_time = (uint16_t)tx_time;
    pdu.max_rx_octets = (uint16_t)rx_octets;
    pdu.max_rx_time = (uint16_t)rx_time;

    return send(link_id, &pdu, 0);
}
