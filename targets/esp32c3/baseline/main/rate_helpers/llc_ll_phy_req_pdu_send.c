/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t llc_ll_phy_req_pdu_send(uint32_t link_id, uint32_t tx_phys,
                               uint32_t rx_phys)
{
    uint8_t pdu[3] = { 0x16, (uint8_t)tx_phys, (uint8_t)rx_phys };
    typedef uint32_t (*send_fn)(uint32_t, uint8_t *, uint32_t);
    send_fn send = (send_fn)r_ip_funcs_p[365];

    return send(link_id, pdu, 0);
}
