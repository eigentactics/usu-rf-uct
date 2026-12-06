/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static void bt_rx_gain_comp_impl(uint32_t, uint32_t)
    __asm__("bt_rx_gain_comp_impl")
    __attribute__((used, noinline));

static void bt_rx_gain_comp_impl(uint32_t a0, uint32_t a1)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60011844u;
    const uint32_t gain = a0 & 0x7fu;
    uint32_t value;

    value = *reg;
    *reg = (value & 0xffffc07fu) | (gain << 7);

    value = *reg;
    *reg = (value & 0xffffff80u) | gain;

    value = *reg;
    *reg = (value & 0xff07ffffu) | ((a1 & 0x1fu) << 19);
}

/* The original consumes incoming a0 and a1 despite its void prototype. */
__attribute__((naked))
void bt_rx_gain_comp(void)
{
    __asm__("tail bt_rx_gain_comp_impl");
}
