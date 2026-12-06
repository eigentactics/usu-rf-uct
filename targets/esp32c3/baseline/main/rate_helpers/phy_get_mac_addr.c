/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_get_mac_addr(uint32_t addr)
{
    uint32_t lo = *(volatile uint32_t *)(uintptr_t)EFUSE_RD_MAC_SPI_SYS_0_REG;
    uint32_t hi = *(volatile uint32_t *)(uintptr_t)EFUSE_RD_MAC_SPI_SYS_1_REG;
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)addr;

    out[5] = (uint8_t)lo;
    out[0] = (uint8_t)(hi >> 8);
    out[2] = (uint8_t)(lo >> 24);
    out[1] = (uint8_t)hi;
    out[3] = (uint8_t)(lo >> 16);
    out[4] = (uint8_t)(lo >> 8);
    out[6] = (uint8_t)(hi >> 24);
    out[7] = (uint8_t)(hi >> 16);

    return addr;
}
