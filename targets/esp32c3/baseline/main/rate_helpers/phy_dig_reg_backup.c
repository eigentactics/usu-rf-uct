/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rom_phy_dig_reg_backup(uint32_t backup, uint32_t buffer_addr);

__attribute__((section(".iram1")))
/* Retail tail-calls with a0/a1 unchanged: both arguments pass through. */
uint32_t phy_dig_reg_backup(uint32_t backup, uint32_t buffer_addr)
{
    return rom_phy_dig_reg_backup(backup, buffer_addr);
}
