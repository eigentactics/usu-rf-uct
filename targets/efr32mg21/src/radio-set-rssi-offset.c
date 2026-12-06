/*
 * Reconstructed EFR32xG21 RAIL RSSI offset request handling.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_d02596bebc40577addedcb0f3fcccabb(uintptr_t handle, int8_t offset);

uint32_t sl_rail_set_rssi_offset(uintptr_t handle, int8_t offset)
{
    return sli_rail_d02596bebc40577addedcb0f3fcccabb(handle == UINTPTR_MAX ? 0 : handle, offset);
}

extern __typeof__(sl_rail_set_rssi_offset) RAIL_SetRssiOffset __attribute__((alias("sl_rail_set_rssi_offset")));
