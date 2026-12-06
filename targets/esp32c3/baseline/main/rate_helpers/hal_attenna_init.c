/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_attenna_init(void)
{
    for (uintptr_t addr = 0x60034314u; addr != 0x600340b4u; addr -= 76u) {
        volatile uint32_t *reg = (volatile uint32_t *)addr;
        *reg &= ~UINT32_C(0x07);
    }

    for (uintptr_t addr = 0x60034314u; addr != 0x600340b4u; addr -= 76u) {
        volatile uint32_t *reg = (volatile uint32_t *)addr;
        *reg &= ~UINT32_C(0x08);
        *reg |= UINT32_C(0x20);
        *reg &= ~UINT32_C(0x10);
    }

    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x600332a8u;
    *reg &= ~UINT32_C(0x07);
    *reg |= UINT32_C(0x20);
}
