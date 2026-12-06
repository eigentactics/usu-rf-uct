/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Alignas(4) extern uint8_t lld_sync_env[];
extern uint32_t r_lld_sync_insert(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t r_lld_sync_insert_eco(uint32_t index, uint32_t a1, uint32_t a2,
                               uint32_t a3, uint32_t a4)
{
    uint32_t address;
    memcpy(&address, lld_sync_env + (index << 2), sizeof address);

    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)address;
    *(volatile uint32_t *)(env + 16) = UINT32_C(2500);
    if (env[87] == 0)
        env[22] = 31;

    return r_lld_sync_insert(index, a1, a2, a3, a4);
}
