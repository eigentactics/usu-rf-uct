/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_readbyte(uint32_t address)
{
    return *(const volatile uint8_t *)(uintptr_t)address;
}
