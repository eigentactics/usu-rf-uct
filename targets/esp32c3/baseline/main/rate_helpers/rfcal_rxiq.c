/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern void rxiq_cover_mg_mp(uint32_t, uint8_t *, uint8_t *, uint32_t);
extern uint32_t stop_tx_tone(uint32_t);

uint32_t rfcal_rxiq(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                   uint32_t arg3, uint32_t arg4)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x7cu);
    uint8_t *const out = (uint8_t *)(uintptr_t)arg3;
    uint8_t iq[2];

    *reg = *reg | 0x08000000u;
    *reg = *reg & 0xefffffffu;

    start_tx_tone_step(1u, arg1, arg2, 0u, 0u, 0u);
    rxiq_cover_mg_mp(arg0, &iq[0], &iq[1], arg4);
    uint32_t result = stop_tx_tone(1u);

    out[0] = iq[0];
    out[1] = iq[1];
    return result;
}
