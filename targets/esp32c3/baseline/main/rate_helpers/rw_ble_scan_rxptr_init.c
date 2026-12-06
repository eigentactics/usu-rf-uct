/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_ble_rxptr_init(void);

uint32_t rw_ble_scan_rxptr_init(void)
{
    return rw_ble_rxptr_init();
}
