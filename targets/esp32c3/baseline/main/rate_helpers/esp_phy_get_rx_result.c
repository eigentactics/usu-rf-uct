/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_rx_result[12];
extern uint8_t esp_rx_valid;

typedef uint32_t rx_word __attribute__((__may_alias__));

uint32_t esp_phy_get_rx_result(void *out)
{
    const volatile rx_word *src =
        (const volatile rx_word *)(const void *)esp_rx_result;
    volatile rx_word *dst = (volatile rx_word *)out;

    dst[0] = src[0];
    uint32_t word1 = src[1];
    uint32_t word2 = src[2];
    dst[1] = word1;
    dst[2] = word2;
    dst[3] = *(const volatile uint8_t *)&esp_rx_valid;

    return (uint32_t)(uintptr_t)out;
}
