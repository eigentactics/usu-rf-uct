/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 active option query.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed(void *handle, uint32_t mask);

uint32_t sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(void *handle)
{
    return sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed(handle, UINT32_C(1) << 7);
}
