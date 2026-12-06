/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_cs_set_txpwr(uint32_t);

uint32_t rw_le_txpwr_toggle_test(void)
{
    uint32_t reg = *(volatile const uint32_t *)(uintptr_t)0x3ffb0210u;
    return rw_le_cs_set_txpwr(((reg >> 16) & 0xffu) == 0u);
}
