/*
 * Reconstructed EFR32xG21 RAIL transmit-power configuration entry point.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_cf50ae1dfb8da3eb68d750f23ae5c9ec(void *rail_handle, void *config_out);

uint32_t RAIL_GetTxPowerConfig(void *rail_handle, void *config_out)
{
    return sli_rail_cf50ae1dfb8da3eb68d750f23ae5c9ec(rail_handle, config_out);
}
