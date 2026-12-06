/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t get_tx_rate(void)
{
    uint32_t reg = *(volatile const uint32_t *)(uintptr_t)0x6000e060u;
    return (reg >> 24) & 0x7fu;
}
