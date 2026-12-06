/*
 * Reconstructed EFR32xG21 RAIL radio time entry point.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_2223a417874d3df58e7836e188fbd679(void);

uint32_t sl_rail_get_time(void *rail_handle)
{
    (void)rail_handle;
    return sli_rail_2223a417874d3df58e7836e188fbd679();
}
