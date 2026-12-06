/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ppRegisterPromisRxCallback(uint32_t);

uint8_t ic_register_promis_rx_cb(void *callback)
{
    return ppRegisterPromisRxCallback((uint32_t)(uintptr_t)callback) != 0;
}
