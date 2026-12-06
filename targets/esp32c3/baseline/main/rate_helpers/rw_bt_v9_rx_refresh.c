/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_bt_v9_rx_status_print(void *rx);
extern uint32_t rw_bt_v9_set_rxundone(void *rx);

uint32_t rw_bt_v9_rx_refresh(void)
{
    void *const rx0 = (void *)(uintptr_t)0x3fcd02c0u;
    void *const rx1 = (void *)(uintptr_t)0x3fcd02e0u;

    rw_bt_v9_rx_status_print(rx0);
    rw_bt_v9_rx_status_print(rx1);
    rw_bt_v9_set_rxundone(rx0);
    return rw_bt_v9_set_rxundone(rx1);
}
