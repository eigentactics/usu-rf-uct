/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

static inline void copy_halfword(uint8_t *dst, const uint8_t *src)
{
    dst[0] = src[0];
    dst[1] = src[1];
}

static inline void copy_word(uint8_t *dst, const uint8_t *src)
{
    dst[0] = src[0];
    dst[1] = src[1];
    dst[2] = src[2];
    dst[3] = src[3];
}

uint32_t llc_ll_connection_param_rsp_pdu_send(uint32_t link_id, void *params)
{
    typedef uint32_t (*send_pdu_fn)(uint32_t, void *, uint32_t);
    const uint8_t *src = params;
    _Alignas(4) uint8_t pdu[28];

    /* Padding bytes 1, 11, 26, and 27 are not initialized. */
    pdu[0] = 0x10;
    copy_halfword(pdu + 2, src + 8);
    copy_halfword(pdu + 4, src + 10);
    copy_halfword(pdu + 6, src + 12);
    copy_halfword(pdu + 8, src + 14);
    pdu[10] = src[39];
    copy_word(pdu + 12, src + 20);
    copy_word(pdu + 16, src + 24);
    copy_word(pdu + 20, src + 28);
    copy_halfword(pdu + 24, src + 32);

    return ((send_pdu_fn)r_ip_funcs_p[1460 / 4])(link_id, pdu, 0);
}
