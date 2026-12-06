/*
 * Reconstructed EFR32xG21 RAIL raw TX level forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint8_t sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369(void *handle);

uint8_t RAIL_GetTxPower(void *handle)
{
    return sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369(handle);
}
