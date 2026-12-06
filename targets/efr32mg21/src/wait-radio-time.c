/*
 * Reconstructed EFR32xG21 RAIL radio timer delay.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_2223a417874d3df58e7836e188fbd679(void);

void sli_rail_880ea347ba5a380aeb65b9c33560ef79(uint32_t delay)
{
    uint32_t start = sli_rail_2223a417874d3df58e7836e188fbd679();
    while (sli_rail_2223a417874d3df58e7836e188fbd679() - start < delay) {
    }
}
