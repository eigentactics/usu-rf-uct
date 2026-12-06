/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

uint32_t hal_mac_get_txq_state(uint32_t queue)
{
    switch (queue) {
    case 0:
        return *(volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_STATE_REG &
               WIFI_MAC_TXQ_STATE_QUEUED_MASK;
    case 1:
        return (*(volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_STATE_REG >>
                WIFI_MAC_TXQ_STATE_RETRY_SHIFT) &
               (WIFI_MAC_TXQ_STATE_RETRY_MASK >>
                WIFI_MAC_TXQ_STATE_RETRY_SHIFT);
    case 2:
        return *(volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_COMPLETE_STATE_REG &
               WIFI_MAC_TXQ_COMPLETE_STATE_MASK;
    default:
        return 0;
    }
}
