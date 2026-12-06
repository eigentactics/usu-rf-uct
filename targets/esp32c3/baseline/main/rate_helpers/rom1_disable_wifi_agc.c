/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

/* The original leaves a0 unchanged, so forward its incoming value. */
static uint32_t rom1_disable_wifi_agc_impl(uint32_t incoming_a0)
    __attribute__((used, noinline, noclone, section(".iram1")));

static uint32_t rom1_disable_wifi_agc_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_01c =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x1cu);
    volatile uint32_t *const reg_034 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x34u);
    volatile uint32_t *const reg_080 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x80u);

    *reg_01c = (*reg_01c & 0xff00ffffu) | 0x007f0000u;
    *reg_034 = *reg_034 | 0x80u;
    *reg_080 = *reg_080 | 0x01u;

    return incoming_a0;
}

__attribute__((naked, section(".iram1")))
uint32_t rom1_disable_wifi_agc(void)
{
    __asm__("tail rom1_disable_wifi_agc_impl");
}
