/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 checked long address setter.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(void *handle, const uint8_t *address, uint8_t index);

uint32_t sl_rail_ieee802154_set_long_address(void *handle, const uint8_t *address, uint8_t index)
{
    if (index > 2) {
        return 33;
    }
    return sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(handle, address, index);
}

extern __typeof__(sl_rail_ieee802154_set_long_address) RAIL_IEEE802154_SetLongAddress __attribute__((alias("sl_rail_ieee802154_set_long_address")));
