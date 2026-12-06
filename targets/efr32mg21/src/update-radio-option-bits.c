/*
 * Reconstructed EFR32xG21 RAIL radio option mask update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

uint32_t sli_rail_fc431c63280fcec9c8f1f2616df249e6(void *handle, uint32_t mask, uint32_t options)
{
    (void)handle;
    const uint32_t state = CORE_EnterCritical();
    const uint32_t previous = REG32(0xb0001ea0u);
    REG32(0xb0001ea0u) = (previous & ~mask) | (options & mask);
    CORE_ExitCritical(state);
    return previous & mask;
}
