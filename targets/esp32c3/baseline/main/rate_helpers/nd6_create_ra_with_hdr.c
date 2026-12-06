/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pbuf_alloc(uint32_t layer, uint32_t length, uint32_t type);

uint32_t nd6_create_ra_with_hdr(uint32_t length)
{
    if (length <= 15u)
        return 0;

    unsigned char *p = pbuf_alloc(54u, length, 640u);
    if (p == 0)
        return 0;

    uint32_t payload_addr = (uint32_t)p[4]
                          | ((uint32_t)p[5] << 8)
                          | ((uint32_t)p[6] << 16)
                          | ((uint32_t)p[7] << 24);
    unsigned char *payload = (unsigned char *)(uintptr_t)payload_addr;

    for (unsigned i = 0; i < 16u; ++i)
        payload[i] = 0;
    payload[0] = 0x86;
    payload[5] = 2;

    p[8] = 16;
    p[9] = 0;
    p[10] = 16;
    p[11] = 0;

    return (uint32_t)(uintptr_t)p;
}
