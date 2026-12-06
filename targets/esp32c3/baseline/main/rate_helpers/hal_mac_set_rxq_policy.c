/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_mac_set_rxq_policy(uint32_t queue, uint32_t policy)
{
    uint32_t addr = UINT32_C(0x600330d8) + (queue << 2);
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)addr;
    uint32_t value = *reg;

    if (policy != 0)
        value |= UINT32_C(2);
    else
        value &= ~UINT32_C(2);

    *reg = value;
}
