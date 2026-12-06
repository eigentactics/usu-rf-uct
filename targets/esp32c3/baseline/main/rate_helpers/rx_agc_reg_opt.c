/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"
#include "phy/regs.h"

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))

static uint32_t rx_agc_reg_opt_impl(uint32_t incoming_a0)
    __asm__("rx_agc_reg_opt_impl")
    __attribute__((used, noinline, section(".iram1")));

static uint32_t rx_agc_reg_opt_impl(uint32_t incoming_a0)
{
    const volatile uint8_t *param = PHY_PARAM_BYTES;
    uint32_t reg;
    uint32_t gain;
    uint32_t upper;

    reg = MMIO32((PHY_AGC_BASE + 0x1b0u));
    MMIO32((PHY_AGC_BASE + 0x1b0u)) = (reg & 0xf01fffffu) | 0x03c00000u;

    reg = MMIO32((PHY_AGC_BASE + 0x34u));
    MMIO32((PHY_AGC_BASE + 0x34u)) = (reg & 0xffffff80u) | 0x20u;

    (void)MMIO32((PHY_AGC_BASE + 0x68u));
    MMIO32((PHY_AGC_BASE + 0x68u)) = 0x404u;

    reg = MMIO32((PHY_AGC_BASE + 0x5cu));
    MMIO32((PHY_AGC_BASE + 0x5cu)) = (reg & 0xfff80000u) | 0x4e20u;

    gain = param[502];
    reg = MMIO32((PHY_AGC_BASE + 0x13cu));
    MMIO32((PHY_AGC_BASE + 0x13cu)) =
        (reg & 0xfe03ffffu) | (((gain - 3u) << 18) & 0x01fc0000u);

    gain = param[502];
    reg = MMIO32((PHY_AGC_BASE + 0x94u));
    MMIO32((PHY_AGC_BASE + 0x94u)) =
        (reg & 0xfffffe03u) | (((gain - 3u) << 2) & 0x1fcu);

    gain = (uint32_t)param[502] - 5u;
    upper = param[501];
    MMIO32((PHY_AGC_BASE + 0xa4u)) = (upper << 15) | gain | (gain << 7);

    return incoming_a0;
}

/* The original leaves a0 untouched. Pass it to the helper as-is. */
__attribute__((naked, section(".iram1")))
uint32_t rx_agc_reg_opt(void)
{
    __asm__("tail rx_agc_reg_opt_impl");
}
