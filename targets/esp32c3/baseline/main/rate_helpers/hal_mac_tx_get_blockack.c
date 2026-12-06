/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

int hal_mac_tx_get_blockack(uint32_t index, void *out)
{
    uint8_t *dst = (uint8_t *)out;
    const uint32_t offset = WIFI_MAC_TXQ_STRIDE * index;
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)(WIFI_MAC_TXQ_BA_STATUS_REG(0) - offset);

    volatile uint8_t *const field0 =
        (volatile uint8_t *)(dst + offsetof(struct hal_mac_blockack, tid));
    volatile uint16_t *const field2 =
        (volatile uint16_t *)(dst + offsetof(struct hal_mac_blockack, sequence));
    volatile uint32_t *const field4 =
        (volatile uint32_t *)(dst + offsetof(struct hal_mac_blockack, bitmap_lo));
    volatile uint32_t *const field8 =
        (volatile uint32_t *)(dst + offsetof(struct hal_mac_blockack, bitmap_hi));

    *field0 = (uint8_t)((*status & WIFI_MAC_TXQ_BA_TID_MASK) >>
                        WIFI_MAC_TXQ_BA_TID_SHIFT);
    *field2 = (uint16_t)(*status & WIFI_MAC_TXQ_BA_SEQUENCE_MASK);
    *field4 = *(volatile uint32_t *)(uintptr_t)(WIFI_MAC_TXQ_BA_BITMAP_LO_REG(0) - offset);
    *field8 = *(volatile uint32_t *)(uintptr_t)(WIFI_MAC_TXQ_BA_BITMAP_HI_REG(0) - offset);

    return 0;
}
