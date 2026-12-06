/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llcp_send_fn)(uint32_t, void *, uint32_t);

static inline void copy_le16(uint8_t *dst, const uint8_t *src)
{
    dst[0] = src[0];
    dst[1] = src[1];
}

uint32_t llc_ll_connection_update_ind_pdu_send(uint32_t link_id, void *params)
{
    const uint8_t *src = params;
    _Alignas(uint32_t) uint8_t pdu[12];

    pdu[0] = 0;
    pdu[1] = src[38];
    copy_le16(pdu + 2, src + 34);
    copy_le16(pdu + 4, src + 40);
    copy_le16(pdu + 6, src + 12);
    copy_le16(pdu + 8, src + 14);
    copy_le16(pdu + 10, src + 36);

    llcp_send_fn send = (llcp_send_fn)r_ip_funcs_p[365];
    return send(link_id, pdu, 0);
}
