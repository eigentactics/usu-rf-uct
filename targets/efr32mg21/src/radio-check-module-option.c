/*
 * Reconstructed EFR32xG21 RAIL module option check forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431(uint32_t checked, uint32_t mask);

uint32_t sli_rail_3efaa4599d6fba5337d4875ea401c7b2(uint32_t tag)
{
    sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431(tag == UINT32_C(0xec450369), 1);
    return 0;
}
