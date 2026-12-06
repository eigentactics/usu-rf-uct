/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*phy_rsp_send_fn)(uint32_t, uint8_t *, uint32_t);

uint32_t llc_ll_phy_rsp_pdu_send(uint32_t link, uint32_t tx_phys,
                                uint32_t rx_phys)
{
    uint8_t pdu[3] = { 0x17u, (uint8_t)tx_phys, (uint8_t)rx_phys };
    phy_rsp_send_fn send = (phy_rsp_send_fn)r_ip_funcs_p[1460u / 4u];

    return send(link, pdu, 0u);
}
