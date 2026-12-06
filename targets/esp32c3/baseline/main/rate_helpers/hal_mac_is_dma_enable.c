/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int hal_mac_is_dma_enable(void)
{
    (void)*(volatile uint32_t *)(uintptr_t)0x60035128u;
    return 0;
}
