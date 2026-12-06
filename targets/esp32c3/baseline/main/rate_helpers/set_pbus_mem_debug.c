/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

static void pbus_write_group(uint32_t reg, unsigned shift, uint32_t first,
                             uint32_t count, const uint32_t *words)
{
    volatile uint32_t *const range = (volatile uint32_t *)(uintptr_t)reg;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x600060c8u;
    volatile uint32_t *const data =
        (volatile uint32_t *)(uintptr_t)0x600060ccu;
    const uint32_t last = first + count - 1u;
    const uint32_t field = (((last << 8) | first) & 0xffffu) << shift;
    const uint32_t mask = 0xffffu << shift;
    uint32_t value = *range;

    *range = (value & ~mask) | field;

    for (uint32_t i = 0; i < count; ++i) {
        *data = words[i];
        value = *control;
        *control = (value & 0xfffc00ffu) |
                   (((first + i + 512u) << 8) & 0x0003ff00u);
        value = *control;
        *control = value & 0xfffcffffu;
    }
}

static uint32_t __attribute__((used, noinline))
pbus_mem_debug_impl(uint32_t, uint32_t, uint32_t, uint32_t,
                    uint32_t, uint32_t, uint32_t, uint32_t,
                    uint32_t, uint32_t) __asm__("pbus_mem_debug_impl");

static uint32_t
pbus_mem_debug_impl(uint32_t rx0, uint32_t rx1, uint32_t rx2, uint32_t rx3,
                    uint32_t tx0, uint32_t tx1, uint32_t tx2, uint32_t tx3,
                    uint32_t pa0_slot, uint32_t pa1_slot)
{
    const uint32_t pa0 = pa0_slot & 0xffffu;
    const uint32_t pa1 = pa1_slot & 0xffffu;
    const uint32_t rx_a[] = {
        (rx0 << 9) | 0x000401ffu, (rx1 << 9) | 0x001401ffu,
        0x00f50000u, 0x00f60000u
    };
    const uint32_t rx_b[] = {
        (rx2 << 9) | 0x000401ffu, (rx3 << 9) | 0x001401ffu
    };
    const uint32_t tx_a[] = {
        (tx0 << 9) | 0x000401ffu, (tx1 << 9) | 0x001401ffu,
        0x00f00000u, 0x00f10000u, 0x00f20000u, 0x00f40000u, 0u, 0u
    };
    const uint32_t tx_b[] = {
        (tx2 << 9) | 0x000401ffu, (tx3 << 9) | 0x001401ffu
    };
    const uint32_t pa_a[] = {
        (pa0 << 9) | 0x004401ffu, 0x00f30000u, 0u
    };
    const uint32_t pa_b[] = {
        (pa1 << 9) | 0x004401ffu, 0x005401ffu
    };
    const uint32_t rx_alt[] = {
        rx_a[0], 0x001717ffu, 0x00f50000u, 0x00f60000u
    };
    const uint32_t tx_alt[] = {
        tx_a[0], 0x0014fdffu,
        0x00f00000u, 0x00f10000u, 0x00f20000u, 0x00f40000u, 0u, 0u
    };

    pbus_write_group(0x600060e0u,  0,  0, 4, rx_a);
    pbus_write_group(0x600060e0u, 16,  4, 2, rx_b);
    pbus_write_group(0x600060e4u,  0,  6, 8, tx_a);
    pbus_write_group(0x600060e4u, 16, 14, 2, tx_b);
    pbus_write_group(0x600060e8u,  0, 16, 3, pa_a);
    pbus_write_group(0x600060e8u, 16, 19, 2, pa_b);
    pbus_write_group(0x600060ecu,  0, 21, 4, rx_alt);
    pbus_write_group(0x600060ecu, 16, 25, 2, rx_b);
    pbus_write_group(0x600060f0u,  0, 27, 8, tx_alt);
    pbus_write_group(0x600060f0u, 16, 35, 2, tx_b);
    pbus_write_group(0x600060f4u,  0, 37, 3, pa_a);
    pbus_write_group(0x600060f4u, 16, 40, 2, pa_b);

    return (uint32_t)phy_printf(
        "set_pbus_mem_debug: rx=0x%x 0x%x 0x%x 0x%x "
        "tx=0x%x 0x%x 0x%x 0x%x pa=0x%x, 0x%x\n",
        (unsigned int)rx0, (unsigned int)rx1,
        (unsigned int)rx2, (unsigned int)rx3,
        (unsigned int)tx0, (unsigned int)tx1,
        (unsigned int)tx2, (unsigned int)tx3,
        (unsigned int)pa0, (unsigned int)pa1);
}

/* The original reads the low halfword of each of the first two stack
   argument slots. Keep the entry stack pointer intact for the helper. */
__attribute__((naked))
uint32_t set_pbus_mem_debug(uint32_t rx0, uint32_t rx1,
                            uint32_t rx2, uint32_t rx3,
                            uint32_t tx0, uint32_t tx1,
                            uint32_t tx2, uint32_t tx3)
{
    __asm__("tail pbus_mem_debug_impl");
}
