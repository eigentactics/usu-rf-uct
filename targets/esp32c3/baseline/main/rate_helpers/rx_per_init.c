/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t set_mac_filter(uint32_t addr_low, uint32_t addr_high);

static void rx_per_update_reg(uintptr_t addr, uint32_t bits)
{
    volatile uint32_t *reg = (volatile uint32_t *)addr;
    uint32_t value = *reg;
    *reg = (value & UINT32_C(0xfffffe00)) | bits;
}

uint32_t rx_per_init(void)
{
    uint32_t result = set_mac_filter(UINT32_C(0x03040506), UINT32_C(0x0102));

    rx_per_update_reg(0x600330d8u, 13u);
    rx_per_update_reg(0x600330dcu, 15u);
    rx_per_update_reg(0x600330e0u, 15u);
    rx_per_update_reg(0x600330e4u, 15u);

    return result;
}
