/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t read_macaddr_from_otp(uint8_t *);

uint32_t fill_txaddr(void)
{
    _Alignas(uint32_t) uint8_t mac[6];
    uint32_t result = read_macaddr_from_otp(mac);

    uint32_t low = (uint32_t)mac[0]
                 | ((uint32_t)mac[1] << 8)
                 | ((uint32_t)mac[2] << 16)
                 | ((uint32_t)mac[3] << 24);
    *(volatile uint32_t *)(uintptr_t)0x60033040u = low;

    uint32_t high = (uint32_t)mac[4] | ((uint32_t)mac[5] << 8);
    *(volatile uint32_t *)(uintptr_t)0x60033044u = high;

    return result;
}
