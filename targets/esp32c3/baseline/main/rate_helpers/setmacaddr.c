/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void setmacaddr(uint32_t addr0, uint32_t addr1)
{
    *(volatile uint32_t *)(uintptr_t)0x60033040u = addr0;
    *(volatile uint32_t *)(uintptr_t)0x60033044u = addr1;
}
