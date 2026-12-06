/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t read_macaddr_from_otp(void *out)
{
    uint32_t lo = *(const volatile uint32_t *)(uintptr_t)0x60008844u;
    uint32_t hi = *(const volatile uint32_t *)(uintptr_t)0x60008848u;
    volatile unsigned char *mac = out;

    mac[5] = (unsigned char)lo;
    mac[1] = (unsigned char)hi;
    mac[2] = (unsigned char)(lo >> 24);
    mac[3] = (unsigned char)(lo >> 16);
    mac[0] = (unsigned char)(hi >> 8);
    mac[4] = (unsigned char)(lo >> 8);

    /* The original leaves a0 unchanged. */
    return (uint32_t)(uintptr_t)out;
}
