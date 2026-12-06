/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 default PHY selection.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern const void *const volatile RAIL_IEEE802154_Phy2p4GHz;
extern uint32_t sli_rail_66d345e90816f39971179025c7079256(void *handle, const void *phy, uint16_t options);

uint32_t sli_rail_d25081615073202245609fde0f0d4fbe(void *handle)
{
    return sli_rail_66d345e90816f39971179025c7079256(handle, RAIL_IEEE802154_Phy2p4GHz, 0);
}
