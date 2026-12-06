/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_rx_result[12];
extern uint8_t esp_rx_valid;

typedef uint32_t alias_word_t __attribute__((__may_alias__));

uint32_t esp_get_lerx_result(uint32_t address)
{
    uintptr_t dst = (uintptr_t)address;

    *(volatile alias_word_t *)(dst + 0u) =
        *(const volatile alias_word_t *)(esp_rx_result + 0u);
    *(volatile alias_word_t *)(dst + 4u) =
        *(const volatile alias_word_t *)(esp_rx_result + 4u);
    *(volatile alias_word_t *)(dst + 8u) =
        *(const volatile alias_word_t *)(esp_rx_result + 8u);

    return *(const volatile uint8_t *)&esp_rx_valid;
}
