/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint16_t sar_rx[];

const void *bt_mesh_set_sar_receiver(const void *receiver)
{
    const volatile unsigned char *src = receiver;
    volatile unsigned char *dst = (volatile unsigned char *)sar_rx;
    uint16_t word = sar_rx[0];
    unsigned int bits;
    unsigned int tail;

    bits = src[0];
    word = (uint16_t)((word & 0xffe0u) | (bits & 0x1fu));
    sar_rx[0] = word;

    bits = src[0];
    word = (uint16_t)((word & 0xff1fu) | (bits & 0xe0u));
    sar_rx[0] = word;

    bits = src[1];
    word = (uint16_t)((word & 0xf0ffu) | ((bits & 0x0fu) << 8));
    sar_rx[0] = word;

    bits = src[1];
    word = (uint16_t)((word & 0x0fffu) | ((bits & 0xf0u) << 8));
    tail = dst[2];
    sar_rx[0] = word;

    bits = src[2];
    dst[2] = (unsigned char)((tail & 0xfcu) | (bits & 0x03u));

    /* The original returns with the incoming value of a0 unchanged. */
    return receiver;
}
