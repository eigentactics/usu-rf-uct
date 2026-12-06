/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_rx_result[12];
extern uint8_t esp_rx_valid;

typedef uint32_t rx_word_t __attribute__((__may_alias__));

uint32_t esp_get_rx_result(void *out)
{
    const volatile rx_word_t *src =
        (const volatile rx_word_t *)(const void *)esp_rx_result;
    volatile rx_word_t *dst = (volatile rx_word_t *)out;

    dst[0] = src[0];
    dst[1] = src[1];
    dst[2] = src[2];

    return *(const volatile uint8_t *)&esp_rx_valid;
}
