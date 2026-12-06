/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llcp_send_fn)(uint32_t, const uint8_t *, uint32_t);

uint32_t llc_llcp_ch_map_update_ind_pdu_send(uint32_t link_id,
                                          uint32_t instant,
                                          uint32_t channel_map_addr)
{
    _Alignas(8) uint8_t pdu[8];
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

    pdu[0] = 1;
    pdu[6] = (uint8_t)instant;
    pdu[7] = (uint8_t)(instant >> 8);
    copy_bytes(pdu + 1, (const void *)(uintptr_t)channel_map_addr, 5);

    llcp_send_fn send = (llcp_send_fn)r_ip_funcs_p[365];
    return send(link_id, pdu, 0);
}
