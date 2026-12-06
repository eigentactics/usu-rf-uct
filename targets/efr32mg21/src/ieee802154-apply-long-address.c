/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 long address filter update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_97099dc7ca7699c8d5ef5cc5413c4a7a(void *handle, uint32_t field, uint32_t is_long,
                                                       uint8_t index, uint32_t short_offset, uint32_t filter_offset,
                                                       const void *value);

uint32_t sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(void *handle, const uint8_t *address, uint8_t index)
{
    return sli_rail_97099dc7ca7699c8d5ef5cc5413c4a7a(handle, 1, 1, (uint8_t)(index + 1u), 0, 8, address);
}
