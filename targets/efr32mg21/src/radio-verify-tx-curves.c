/*
 * Reconstructed EFR32xG21 RAIL TX power curves verification forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_16822bd2b86dc02570b9f84b6dbd610e(const void *configuration);

uint32_t RAIL_VerifyTxPowerCurves(const void *configuration)
{
    return sli_rail_16822bd2b86dc02570b9f84b6dbd610e(configuration);
}
