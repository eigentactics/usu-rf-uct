/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t con_evt_func_cb;

uint32_t ble_con_evt_cb_register(uint32_t callback)
{
    con_evt_func_cb = callback;
    return callback;
}
