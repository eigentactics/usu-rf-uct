/*
 * Reconstructed EFR32xG21 RAIL radio state mode validation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

uint32_t sli_rail_a690160bdcee277d32012935fb6dead8(uint8_t mode)
{
    return mode == 1 || mode == 2 || mode == 4;
}
