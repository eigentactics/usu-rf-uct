/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_ll_reset_rand_addr(void);

uint32_t esp_ble_clear_rand_addr(void)
{
    return ble_ll_reset_rand_addr();
}
