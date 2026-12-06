/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t llc_ll_connection_param_req_pdu_send(uint32_t link_id, void *params)
{
    typedef uint32_t (*send_fn)(uint32_t, void *, uint32_t);
    const unsigned char *src = params;
    _Alignas(uint32_t) unsigned char pdu[28];

    /* Offsets 1 and 11 are padding and are left unwritten. */
    pdu[0] = 15;
    for (unsigned int i = 0; i < 8; ++i)
        pdu[2 + i] = src[8 + i];
    pdu[10] = src[39];
    for (unsigned int i = 0; i < 14; ++i)
        pdu[12 + i] = src[20 + i];

    return ((send_fn)r_ip_funcs_p[365])(link_id, pdu, 0);
}
