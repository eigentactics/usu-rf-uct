/*
 * Reconstructed EFR32xG21 RAIL radio-state accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RAC_STATUS (*(const volatile uint32_t *)UINT32_C(0xb802000c))
#define FALLBACK_STATUS (*(const volatile uint32_t *)UINT32_C(0xb801c014))

enum {
    RADIO_IDLE = 1,
    RADIO_RX = 2,
    RADIO_RX_ACTIVE = 3,
    RADIO_TX = 4,
    RADIO_TX_ACTIVE = 5,
    RAC_RX_FRAME = 3,
    RAC_RX_TO_TX = 7,
    RAC_TX = 9,
    RAC_TX_TO_TX = 12,
};

uint8_t sli_rail_a4b57b9485a34098ab089f4c182a3c25(void *rail_handle)
{
    (void)rail_handle;
    uint32_t state = (RAC_STATUS >> 24) & 15;
    if (state == 0 || state > RAC_TX_TO_TX) {
        return (FALLBACK_STATUS & 6) ? RADIO_TX : RADIO_IDLE;
    }
    if (state <= RAC_RX_TO_TX) {
        return state == RAC_RX_FRAME ? RADIO_RX_ACTIVE : RADIO_RX;
    }
    return state == RAC_TX ? RADIO_TX_ACTIVE : RADIO_TX;
}
