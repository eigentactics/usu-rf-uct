/*
 * Reconstructed EFR32xG21 RAIL HFXO clock rate forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t SystemHFXOClockGet(void);

uint32_t sli_rail_29728e9d96985f5babe5fba5eab67a2d(void)
{
    return SystemHFXOClockGet();
}
