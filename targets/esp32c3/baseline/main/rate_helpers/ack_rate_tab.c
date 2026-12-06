/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ack_rate_tab(uint32_t rate)
{
    if (rate > 15u)
        rate = (rate & 15u) + 64u;

    uint32_t word = rate | (rate << 8) | (rate << 16) | (rate << 24);

    *(volatile uint32_t *)(uintptr_t)0x60033404u = word;
    *(volatile uint32_t *)(uintptr_t)0x60033408u = word;
    *(volatile uint32_t *)(uintptr_t)0x6003340cu = word;

    return word;
}
