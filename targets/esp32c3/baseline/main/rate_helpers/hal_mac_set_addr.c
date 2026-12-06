/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

/* The register offsets from the interface's WIFI_MAC_ADDR_LO_REG. */
#define ADDR_OFF(reg) (reg(0) - WIFI_MAC_ADDR_LO_REG(0))

_Static_assert((WIFI_MAC_ADDR_LO_REG(0) & 7u) == 0, "8-byte aligned entries");
void hal_mac_set_addr(uint32_t index, const uint8_t *addr)
{
    const volatile uint8_t *bytes = addr;
    uint32_t low = (uint32_t)bytes[1] << 8;
    low |= (uint32_t)bytes[0];
    low |= (uint32_t)bytes[2] << 16;
    low |= (uint32_t)bytes[3] << 24;

    /* WIFI_MAC_ADDR_LO_REG(index), in the shape retail computes it. */
    const uint32_t base = (index + (WIFI_MAC_ADDR_LO_REG(0) >> 3)) << 3;
    *(volatile uint32_t *)(uintptr_t)base = low;

    uint32_t high = (uint32_t)bytes[5] << 8;
    high |= (uint32_t)bytes[4];
    *(volatile uint32_t *)(uintptr_t)(base + ADDR_OFF(WIFI_MAC_ADDR_HI_REG)) = high;
    *(volatile uint32_t *)(uintptr_t)(base + ADDR_OFF(WIFI_MAC_ADDR_MASK_LO_REG)) = UINT32_MAX;
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(base + ADDR_OFF(WIFI_MAC_ADDR_MASK_HI_REG));
    *reg = UINT32_C(0x0000ffff);
    const uint32_t value = *reg;
    *reg = value | WIFI_MAC_ADDR_ENABLE;
}
