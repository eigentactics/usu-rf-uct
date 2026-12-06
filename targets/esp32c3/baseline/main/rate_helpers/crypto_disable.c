/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void crypto_disable(void)
{
    *(volatile uint32_t *)(uintptr_t)0x60033800u = 0;
    *(volatile uint32_t *)(uintptr_t)0x60033814u = 0;
}
