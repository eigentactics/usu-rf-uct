/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void mem_read_func(void)
{
    (void)*(volatile uint32_t *)(uintptr_t)0x600061fcu;
}
