/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

__attribute__((section(".iram1")))
uint32_t rom1_enable_wifi_agc(void)
{
    /* The original leaves the incoming value of a0 unchanged. */
    register uint32_t result __asm__("a0");
    __asm__ volatile ("" : "=r"(result) : : "memory");

    volatile uint32_t *const reg80 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x80));
    volatile uint32_t *const reg1c =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x1c));
    volatile uint32_t *const reg34 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x34));

    *reg80 = *reg80 & UINT32_C(0xfffffffe);
    *reg1c = (*reg1c & UINT32_C(0xff00ffff)) | UINT32_C(0x00200000);
    *reg34 = *reg34 | UINT32_C(0x00000080);

    __asm__ volatile ("" : "+r"(result) : : "memory");
    return result;
}
