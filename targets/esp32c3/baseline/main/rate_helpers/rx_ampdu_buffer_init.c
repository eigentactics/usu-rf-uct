/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t RX_bufflk_start;
extern uint32_t rx_ampdu_buffer_fresh(void);

uint32_t rx_ampdu_buffer_init(void)
{
    uint32_t result = rx_ampdu_buffer_fresh();
    *(volatile uint32_t *)(uintptr_t)0x60033088u = RX_bufflk_start;
    return result;
}
