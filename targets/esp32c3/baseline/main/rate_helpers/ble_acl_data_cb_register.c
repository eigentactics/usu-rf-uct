/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_acl_data_rx_cb;
extern uint32_t ble_acl_data_tx_cb;

uint32_t ble_acl_data_cb_register(uint32_t rx_cb, uint32_t tx_cb)
{
    ble_acl_data_rx_cb = rx_cb;
    ble_acl_data_tx_cb = tx_cb;
    return rx_cb;
}
