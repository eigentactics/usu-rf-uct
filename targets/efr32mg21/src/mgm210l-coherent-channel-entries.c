/*
 * Reconstructed MGM210L coherent IEEE 802.15.4 channel entries.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "sl_rail_types.h"

extern const uint32_t ieee802154_2p4_coherent_11_25_modemConfig[];
extern sl_rail_channel_config_entry_attr_t channelConfigEntryAttr_1;
extern const uint8_t stackInfo_1[];

_Static_assert(sizeof(sl_rail_channel_config_entry_t) == 36, "Unexpected RAIL channel entry ABI");

const sl_rail_channel_config_entry_t ieee802154_2p4_coherent_channels[2] = {
    {
        .phy_config_delta_add = ieee802154_2p4_coherent_11_25_modemConfig,
        .base_frequency_hz = 2405000000,
        .channel_spacing_hz = 5000000,
        .physical_channel_offset = 11,
        .channel_number_start = 11,
        .channel_number_end = 25,
        .max_power_ddbm = 125,
        .p_attr = &channelConfigEntryAttr_1,
        .entry_type = SL_RAIL_CH_TYPE_NORMAL,
        .p_stack_info = stackInfo_1,
    },
    {
        .phy_config_delta_add = ieee802154_2p4_coherent_11_25_modemConfig,
        .base_frequency_hz = 2405000000,
        .channel_spacing_hz = 5000000,
        .physical_channel_offset = 11,
        .channel_number_start = 26,
        .channel_number_end = 26,
        .max_power_ddbm = 115,
        .p_attr = &channelConfigEntryAttr_1,
        .entry_type = SL_RAIL_CH_TYPE_NORMAL,
        .p_stack_info = stackInfo_1,
    },
};
