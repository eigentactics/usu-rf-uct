/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llcp_send_fn)(uint32_t, const void *, uint32_t);

uint32_t llc_llcp_phy_upd_ind_pdu_send(uint32_t link_id,
                                      uint32_t m_to_s_phy,
                                      uint32_t s_to_m_phy,
                                      uint32_t instant)
{
    _Alignas(8) uint8_t pdu[6];

    pdu[0] = 0x18;
    pdu[1] = (uint8_t)m_to_s_phy;
    pdu[2] = (uint8_t)s_to_m_phy;
    /* Byte 3 is padding and is not written by the original. */
    pdu[4] = (uint8_t)instant;
    pdu[5] = (uint8_t)(instant >> 8);

    llcp_send_fn send = (llcp_send_fn)r_ip_funcs_p[365];
    return send(link_id, pdu, 0);
}
