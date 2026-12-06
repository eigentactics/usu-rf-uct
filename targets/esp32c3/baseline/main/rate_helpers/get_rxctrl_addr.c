/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t read_word(uint32_t addr)
{
    return *(const volatile uint32_t *)(uintptr_t)addr;
}

uint32_t get_rxctrl_addr(void *arg0, void *arg1)
{
    (void)arg0;
    (void)arg1;

    uint32_t base = read_word(0x60033c64u) & 0xfff00000u;
    uint32_t offset = read_word(0x60033094u);
    uint32_t addr = read_word(base + offset + 4u);
    uint32_t adjustment = read_word(0x60033080u) & 0xffu;

    return addr + adjustment;
}
