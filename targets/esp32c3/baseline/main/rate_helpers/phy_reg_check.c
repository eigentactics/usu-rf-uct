/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t coex_pti_print(void);

static void print_register_range(const char *format, uint32_t start,
                                 uint32_t end)
{
    for (uint32_t addr = start; addr < end; addr += 4u) {
        uint32_t value = *(volatile uint32_t *)(uintptr_t)addr;
        phy_printf(format, addr - start, value);
    }
}

uint32_t phy_reg_check(void)
{
    print_register_range("saradc 0x%x: 0x%x\n", 0x60008800u, 0x60008918u);
    print_register_range("rtc 0x%x: 0x%x\n", 0x60008000u, 0x60008158u);
    print_register_range("i2c_mst 0x%x: 0x%x\n", 0x6000e000u, 0x6000e178u);
    print_register_range("fe 0x%x: 0x%x\n", 0x60006000u, 0x600061e8u);
    print_register_range("apbsar 0x%x: 0x%x\n", 0x60040000u, 0x6004007cu);
    print_register_range("apbctrl 0x%x: 0x%x\n", 0x60026000u, 0x600260d4u);
    print_register_range("btagc 0x%x: 0x%x\n", 0x60011800u, 0x60011900u);
    print_register_range("btreg 0x%x: 0x%x\n", 0x60011000u, 0x600110e4u);
    print_register_range("agc 0x%x: 0x%x\n", 0x6001c000u, 0x6001c1ccu);
    print_register_range("bbreg 0x%x: 0x%x\n", 0x6001d000u, 0x6001d0a8u);
    print_register_range("bbtx 0x%x: 0x%x\n", 0x6001c400u, 0x6001c464u);
    print_register_range("brx 0x%x: 0x%x\n", 0x6001c800u, 0x6001c89cu);
    print_register_range("nrx 0x%x: 0x%x\n", 0x6001cc00u, 0x6001cd68u);
    return coex_pti_print();
}
