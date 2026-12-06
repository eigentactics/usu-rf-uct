/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void wapi_sm_set_header(uint8_t *header, uint32_t length, uint32_t subtype)
{
    const uint32_t encoded_length =
        ((length << 8) & UINT32_C(0xffff)) | (length >> 8);

    header[1] = 1;
    header[2] = 1;
    header[8] = (uint8_t)encoded_length;
    header[0] = 0;
    header[3] = (uint8_t)subtype;
    header[4] = 0;
    header[5] = 0;
    header[6] = 0;
    header[7] = 0;
    header[9] = (uint8_t)(encoded_length >> 8);
    header[10] = 0;
    header[11] = 0;
}
