/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

uint32_t ram_pbus_force_mode(uint32_t mode)
{
    volatile uint32_t *const ctrl = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x104u);
    volatile uint32_t *const mux = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x10cu);
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)SYSCON_WIFI_BB_CFG_REG;
    volatile uint32_t *const pulse = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x2cu);

    if (mode != 0u) {
        *mux &= 0xf7ffffffu;
        *ctrl |= 1u;
        return mode;
    }

    *ctrl &= 0xfffffffeu;
    *mux |= 0x08000000u;
    if ((*status & 2u) == 0u)
        return 0u;

    ets_delay_us(1u);
    *pulse = (*pulse & 0x00ffffffu) | 0x32000000u;
    *pulse |= 0x00800000u;

    /* The original returns with whatever the final delay leaves in a0. */
    register uint32_t result __asm__("a0") = 2u;
    __asm__ volatile (
        "call ets_delay_us"
        : "+r" (result)
        :
        : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
          "a1", "a2", "a3", "a4", "a5", "a6", "a7", "memory"
    );

    *pulse &= 0xff7fffffu;
    return result;
}
