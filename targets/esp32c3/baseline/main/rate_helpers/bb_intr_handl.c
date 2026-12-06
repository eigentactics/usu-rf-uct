/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bb_intr_handl(void)
{
    (void)*(volatile uint32_t *)(uintptr_t)0x6001d04cu;
}
