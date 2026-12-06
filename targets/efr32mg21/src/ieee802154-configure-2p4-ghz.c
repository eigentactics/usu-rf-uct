/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 2.4 GHz PHY dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t (*configure_phy_t)(void *);

extern uint32_t sli_rail_32889d97e4b61459c43022425a5ba12c(void *handle, configure_phy_t initialize);
extern uint32_t sli_rail_d25081615073202245609fde0f0d4fbe(void *handle);

uint32_t sl_rail_ieee802154_config_2p4_ghz_radio(void *handle)
{
    return sli_rail_32889d97e4b61459c43022425a5ba12c(handle, sli_rail_d25081615073202245609fde0f0d4fbe);
}

extern __typeof__(sl_rail_ieee802154_config_2p4_ghz_radio) RAIL_IEEE802154_Config2p4GHzRadio __attribute__((alias("sl_rail_ieee802154_config_2p4_ghz_radio")));
