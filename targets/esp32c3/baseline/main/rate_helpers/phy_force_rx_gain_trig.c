/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

/*
 * The original leaves a0 untouched on the early return. On the other
 * path it returns with whatever ets_delay_us left in a0.
 */
static __attribute__((used, noinline))
uint32_t phy_force_rx_gain_trig_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x104u);
    volatile uint32_t *const gain =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x2cu);

    if ((*status & 1u) == 0u)
        return incoming_a0;

    *gain = (*gain & 0x00ffffffu) | 0x46000000u;
    *gain = *gain | 0x00800000u;

    register uint32_t a0 __asm__("a0") = 1u;
    __asm__ volatile (
        "call ets_delay_us"
        : "+r"(a0)
        :
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    uint32_t result = a0;

    *gain = *gain & 0xff7fffffu;
    return result;
}

__attribute__((naked))
uint32_t phy_force_rx_gain_trig(void)
{
    __asm__("tail phy_force_rx_gain_trig_impl");
}
