/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom1_tx_paon_set(void);

/*
 * The original leaves a0 unchanged. Name it as an incoming argument in
 * the definition so the RV32 ABI returns the same bits in a0.
 */
uint32_t rom1_tx_paon_set_impl(uint32_t incoming_a0)
    __asm__("rom1_tx_paon_set");

uint32_t rom1_tx_paon_set_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_1d000 = (volatile uint32_t *)(uintptr_t)DR_REG_BB_BASE;
    volatile uint32_t *const reg_060f8 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xf8u);
    volatile uint32_t *const reg_1d06c = (volatile uint32_t *)(uintptr_t)(DR_REG_BB_BASE + 0x6cu);
    volatile uint32_t *const reg_1c400 = (volatile uint32_t *)(uintptr_t)(uint32_t)PHY_BBTX_BASE;

    *reg_1d000 = (*reg_1d000 & 0xffe007ffu) | 0x0000a000u;
    *reg_060f8 = (*reg_060f8 & 0xffff00ffu) | 0x00009600u;
    (void)*reg_1d06c;
    *reg_1d06c = 0x0782a094u;
    *reg_1c400 = *reg_1c400 & 0xfff8ffffu;

    return incoming_a0;
}
