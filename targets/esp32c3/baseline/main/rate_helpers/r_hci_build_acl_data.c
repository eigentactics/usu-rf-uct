/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_hci_build_acl_data(void *arg)
{
    const unsigned char *src = arg;
    uint32_t first = (uint32_t)src[12] | ((uint32_t)src[13] << 8);
    uint32_t payload = (uint32_t)src[20]
                     | ((uint32_t)src[21] << 8)
                     | ((uint32_t)src[22] << 16)
                     | ((uint32_t)src[23] << 24);
    uint32_t header = payload - UINT32_C(4);
    unsigned char *dst = (unsigned char *)(uintptr_t)header;

    dst[0] = (unsigned char)first;
    dst[1] = (unsigned char)(first >> 8);

    /* Read the second field after the first two stores in case they overlap. */
    uint32_t second = (uint32_t)src[14] | ((uint32_t)src[15] << 8);
    dst[2] = (unsigned char)second;
    dst[3] = (unsigned char)(second >> 8);

    return header;
}
