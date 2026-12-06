/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_register_pm_tx_null_cb(uint32_t);

uint8_t ic_register_pm_tx_null_cb(void *callback)
{
    if (!callback)
        return 0;

    (void)pm_register_pm_tx_null_cb((uint32_t)(uintptr_t)callback);
    return 1;
}
