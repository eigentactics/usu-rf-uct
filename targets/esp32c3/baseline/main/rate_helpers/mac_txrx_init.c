/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

void mac_txrx_init(void)
{
    REG32(0x60033c6cu) |= 0x8080a000u;
    REG32(0x60033c6cu) |= 0x00000100u;

    for (uintptr_t addr = 0x600330d8u; addr < 0x600330e8u; addr += 4u) {
        REG32(addr) |= 0x00000040u;
        REG32(addr) |= 0x00000020u;
    }

    REG32(0x60033c74u) |= 0x00000008u;
    REG32(0x60033100u) &= 0x0000ffffu;
    REG32(0x60033104u) &= 0x0000ffffu;
    REG32(0x60033108u) &= 0x0000ffffu;
    REG32(0x6003310cu) &= 0x0000ffffu;
    REG32(0x60033100u) |= 0x01000000u;
    REG32(0x60033104u) |= 0x01000000u;
    REG32(0x60033100u) |= 0x04000000u;
    REG32(0x60033104u) |= 0x04000000u;

    REG32(0x60033c6cu) |= 0x00000200u;
    REG32(0x60033114u) &= 0xffffff0fu;
    REG32(0x60033118u) |= 0x80000000u;
    REG32(0x60033118u) = (REG32(0x60033118u) & 0xf00fffffu) | 0x01b00000u;
    REG32(0x60033c78u) |= 0x00000003u;

    REG32(0x60033c10u) = (REG32(0x60033c10u) & 0xfffff000u) | 0x000000f0u;
    REG32(0x60033c10u) |= 0x80000000u;
    REG32(0x60033c10u) |= 0x40000000u;
    REG32(0x60033c14u) = (REG32(0x60033c14u) & 0xfffff000u) | 0x000000f0u;
    REG32(0x60033c18u) = (REG32(0x60033c18u) & 0xfffff000u) | 0x000000f0u;
    REG32(0x60033c94u) = (REG32(0x60033c94u) & 0xffffff0fu) | 0x00000040u;
    REG32(0x60033c54u) |= 0x7fff0000u;
    REG32(0x60033c54u) |= 0x80000000u;
    REG32(0x60033c88u) &= 0xf0ffffffu;
    REG32(0x600332b8u) |= 0x00000002u;
    REG32(WIFI_MAC_RX_CTRL_REG) &= ~WIFI_MAC_RX_CTRL_ENABLE;
}
