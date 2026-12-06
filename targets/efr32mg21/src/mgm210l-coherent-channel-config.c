/*
 * Reconstructed MGM210L coherent IEEE 802.15.4 channel descriptor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "sl_rail_types.h"

extern const uint32_t ieee802154_2p4_coherent_modemConfigBase[];
extern const sl_rail_channel_config_entry_t ieee802154_2p4_coherent_channels[2];

_Static_assert(sizeof(sl_rail_channel_config_t) == 24, "Unexpected RAIL channel descriptor ABI");
_Static_assert(sizeof(sl_rail_channel_config_entry_t) == 36, "Unexpected RAIL channel entry ABI");

const sl_rail_channel_config_t ieee802154_2p4_coherent_channelConfig = {
    .phy_config_base = ieee802154_2p4_coherent_modemConfigBase,
    .phy_config_delta_subtract = NULL,
    .p_entries = ieee802154_2p4_coherent_channels,
    .number_of_entries = sizeof(ieee802154_2p4_coherent_channels)
                         / sizeof(ieee802154_2p4_coherent_channels[0]),
    .signature = 0x3de52c2f,
    .xtal_frequency_hz = 38400000,
};
