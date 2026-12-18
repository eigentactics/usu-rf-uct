/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_bufflk_start;
/* Retail calls rx_ampdu_buffer_fresh with its own a0-a1 untouched, and the callee reads both (argfix batch, 2026-12-17). */
extern uint32_t rx_ampdu_buffer_fresh(void *buffer, void *size_arg);

uint32_t rx_ampdu_buffer_init(void *buffer, void *size_arg)
{
    uint32_t result = rx_ampdu_buffer_fresh(buffer, size_arg);
    *(volatile uint32_t *)(uintptr_t)0x60033088u = RX_bufflk_start;
    return result;
}
