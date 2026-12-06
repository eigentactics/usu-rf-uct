/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ble_isr_state[92];

uint32_t r_ble_isr_error_state_get(void)
{
    return (uint32_t)(uintptr_t)ble_isr_state;
}
