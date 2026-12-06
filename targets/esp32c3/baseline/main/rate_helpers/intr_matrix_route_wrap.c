/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t intr_matrix_route_wrap(uint32_t source, uint32_t interrupt)
{
    uint32_t address = (source + UINT32_C(0x18030800)) << 2;
    *(volatile uint32_t *)(uintptr_t)address = interrupt;
    return address;
}
