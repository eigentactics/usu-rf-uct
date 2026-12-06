/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void mac_write(void *address, uint32_t value)
{
    *(volatile uint32_t *)address = value;
}
