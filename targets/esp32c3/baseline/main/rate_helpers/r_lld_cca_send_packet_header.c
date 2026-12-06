/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_lld_cca_send_packet_header(void *header)
{
    typedef void (*osi_call_t)(uint32_t);
    typedef uint32_t (*ip_call_t)(uint32_t);

    ((osi_call_t)r_osi_funcs_p[228 / 4])(80u);
    uint32_t result = ((ip_call_t)r_ip_funcs_p[(4096 - 1672) / 4])(1u);

    volatile unsigned char *byte = header;
    *byte = (unsigned char)(*byte | 0x10u);

    return result;
}
