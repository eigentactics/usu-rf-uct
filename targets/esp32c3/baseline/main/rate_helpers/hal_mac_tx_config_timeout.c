/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int hal_mac_tx_config_timeout(void *config, uint32_t timeout)
{
    uint32_t index = ((const unsigned char *)config)[4];
    uintptr_t address = (uintptr_t)0x60033d04u - (uintptr_t)index * 8u;
    volatile uint32_t *reg = (volatile uint32_t *)address;
    uint32_t value = *reg;

    *reg = (value & 0xfffff000u) | (timeout & 0x00000fffu);
    return 0;
}
