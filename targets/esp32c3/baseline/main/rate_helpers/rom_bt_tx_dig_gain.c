/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t load_gain_word(const volatile uint8_t *p)
{
    uint32_t b1 = p[1];
    uint32_t b0 = p[0];
    uint32_t b2 = p[2];
    uint32_t b3 = p[3];

    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

uint32_t rom_bt_tx_dig_gain(uint32_t address)
{
    const volatile uint8_t *p = (const volatile uint8_t *)(uintptr_t)address;

    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x14u) = load_gain_word(p);
    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x18u) = load_gain_word(p + 4);
    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x1cu) = load_gain_word(p + 8);
    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x20u) = load_gain_word(p + 12);

    return address;
}
