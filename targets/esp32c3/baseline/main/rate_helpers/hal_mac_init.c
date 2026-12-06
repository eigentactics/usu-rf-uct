/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_get_tx_blocks_retention_mask(void);

int hal_mac_init(void)
{
    uint32_t retention_mask = pm_get_tx_blocks_retention_mask();
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x60033ca0u;
    uint32_t value = *reg;

    *reg = value & ~((retention_mask & 0x00ff0000u) | 0x00001000u);
    return 0;
}
