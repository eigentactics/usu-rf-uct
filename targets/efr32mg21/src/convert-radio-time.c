/*
 * Reconstructed EFR32xG21 RAIL radio counter time conversion.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint64_t sli_rail_c51be8ee5a1368e218ec48a993030c0a(void);
extern uint32_t sli_rail_3d752c35229134eb0acd91db488d7c4c(uint64_t ticks);

uint32_t sli_rail_2223a417874d3df58e7836e188fbd679(void)
{
    return sli_rail_3d752c35229134eb0acd91db488d7c4c(sli_rail_c51be8ee5a1368e218ec48a993030c0a());
}
