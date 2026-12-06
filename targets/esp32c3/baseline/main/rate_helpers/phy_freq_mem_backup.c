/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rom_phy_freq_mem_backup(void);

__attribute__((section(".iram1")))
uint32_t phy_freq_mem_backup(void)
{
    return rom_phy_freq_mem_backup();
}
