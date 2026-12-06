/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((used, noinline))
static uint32_t bt_rx_sat_gain_impl(uint32_t entry_a0)
{
    *(volatile uint32_t *)(uintptr_t)0x60011858u = entry_a0;
    *(volatile uint32_t *)(uintptr_t)0x6001185cu = entry_a0;
    return entry_a0;
}

__attribute__((naked))
uint32_t bt_rx_sat_gain(void)
{
    /* The original consumes the entry value of a0 despite its void parameter list. */
    __asm__("tail bt_rx_sat_gain_impl");
}
