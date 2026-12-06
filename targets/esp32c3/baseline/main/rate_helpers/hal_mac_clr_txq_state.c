/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

int hal_mac_clr_txq_state(uint32_t selector, uint32_t value)
{
    volatile uint32_t *reg;
    uint32_t state;

    switch (selector) {
    case 0:
        reg = (volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_STATE_CLR_REG;
        state = *reg;
        *reg = (state & ~WIFI_MAC_TXQ_STATE_QUEUED_MASK) |
               (value & WIFI_MAC_TXQ_STATE_QUEUED_MASK);
        break;
    case 1:
        reg = (volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_STATE_CLR_REG;
        state = *reg;
        *reg = (state & ~WIFI_MAC_TXQ_STATE_RETRY_MASK) |
               ((value << WIFI_MAC_TXQ_STATE_RETRY_SHIFT) &
                WIFI_MAC_TXQ_STATE_RETRY_MASK);
        break;
    case 2:
        reg = (volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_COMPLETE_CLR_REG;
        state = *reg;
        *reg = state | value;
        break;
    default:
        break;
    }

    return 0;
}
