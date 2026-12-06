/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 checked data frame pending option.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(void *handle);
extern uint32_t sli_rail_a9bb67b608f5883ed6b475e254b2ae21(void *handle, uint8_t enable);

uint32_t sl_rail_ieee802154_enable_data_frame_pending(void *handle, uint8_t enable)
{
    if (!sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(handle)) {
        return 2;
    }
    return sli_rail_a9bb67b608f5883ed6b475e254b2ae21(handle, enable);
}

extern __typeof__(sl_rail_ieee802154_enable_data_frame_pending) RAIL_IEEE802154_EnableDataFramePending __attribute__((alias("sl_rail_ieee802154_enable_data_frame_pending")));
