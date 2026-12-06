/*
 * Reconstructed EFR32xG21 RAIL captured radio counter conversion.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint64_t sli_rail_d719a3d2ca6e46eb867c00e49830ab76(uint32_t low, uint32_t past);
extern uint32_t sli_rail_3d752c35229134eb0acd91db488d7c4c(uint64_t ticks);

uint32_t sli_rail_34bce41ab8660dd545debb2103a67a60(uint32_t captured)
{
    return sli_rail_3d752c35229134eb0acd91db488d7c4c(sli_rail_d719a3d2ca6e46eb867c00e49830ab76(captured, 1));
}
