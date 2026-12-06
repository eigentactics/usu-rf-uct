/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 checked PAN ID setter.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_7f52347882ddbba7a077ea8579225490(void *handle, uint16_t address, uint8_t index);

uint32_t sl_rail_ieee802154_set_pan_id(void *handle, uint16_t address, uint8_t index)
{
    if (index > 2) {
        return 33;
    }
    return sli_rail_7f52347882ddbba7a077ea8579225490(handle, address, index);
}

extern __typeof__(sl_rail_ieee802154_set_pan_id) RAIL_IEEE802154_SetPanId __attribute__((alias("sl_rail_ieee802154_set_pan_id")));
