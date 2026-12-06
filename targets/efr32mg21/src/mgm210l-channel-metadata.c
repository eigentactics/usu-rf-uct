/*
 * Reconstructed MGM210L IEEE 802.15.4 channel attributes and stack info.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "sl_rail_types.h"

static sl_rail_channel_config_entry_attr_t reconstructed_channel_attributes
    __attribute__((used, section(".data.channelConfigEntryAttr_1"))) = {
    .rx_ir_cal_values = SL_RAIL_IR_CAL_VALUES_RX_UNINIT,
};

_Alignas(4) static const sl_rail_stack_info_common_t reconstructed_stack_info
    __attribute__((used, section(".rodata.stackInfo_1"))) = {
    .protocol_id = SL_RAIL_PTI_PROTOCOL_CUSTOM,
    .phy_id = 0,
};
