/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint32_t sar_tx;

void bt_mesh_set_sar_transmitter(const uint8_t *data)
{
    const volatile uint8_t *src = data;
    uint32_t byte = src[0];
    uint32_t word = sar_tx;

    word = (word & UINT32_C(0xfffffff0)) | (byte & UINT32_C(0x0f));
    sar_tx = word;

    byte = src[0];
    word = (word & UINT32_C(0xffffff0f)) | (byte & UINT32_C(0xf0));
    sar_tx = word;

    byte = src[1];
    word = (word & UINT32_C(0xfffff0ff)) | ((byte & UINT32_C(0x0f)) << 8);
    sar_tx = word;

    byte = src[1];
    word = (word & UINT32_C(0xffff0fff)) | ((byte >> 4) << 12);
    sar_tx = word;

    byte = src[2];
    word = (word & UINT32_C(0xfff0ffff)) | ((byte & UINT32_C(0x0f)) << 16);
    sar_tx = word;

    byte = src[2];
    word = (word & UINT32_C(0xff0fffff)) | ((byte >> 4) << 20);
    sar_tx = word;

    byte = src[3];
    word = (word & UINT32_C(0xf0ffffff)) | ((byte & UINT32_C(0x0f)) << 24);
    sar_tx = word;
}
