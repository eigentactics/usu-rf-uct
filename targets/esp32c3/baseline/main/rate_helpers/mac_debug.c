/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

static inline uint32_t mac_debug_read_word(uintptr_t address)
{
    return *(volatile uint32_t *)address;
}

uint32_t mac_debug(void)
{
    phy_printf("Tx Over 0x%x\n",
               (unsigned)(mac_debug_read_word(0x60033c68u) & 0xffu));
    phy_printf("txq_length=0x%x\n",
               (unsigned)(mac_debug_read_word(0x600342f8u) & 0xfffu));

    const uint32_t saved_link = mac_debug_read_word(0x60033d08u);
    const uint32_t reported_link = mac_debug_read_word(0x60033d08u);
    phy_printf("txq_link_addr=0x%x\n",
               (unsigned)(reported_link & 0xfffffu));

    const uintptr_t descriptor = 0x3fc00000u | (saved_link & 0xfffffu);
    phy_printf("txq_length_s=0x%x\n",
               (unsigned)mac_debug_read_word(descriptor));

    phy_printf("TXHOLD_OFDM=0x%x\n",
               (unsigned)((mac_debug_read_word(0x60033d18u) >> 8) & 0xffu));
    phy_printf("TXHOLD_CCK=0x%x\n",
               (unsigned)(mac_debug_read_word(0x60033d18u) & 0xffu));
    phy_printf("BB_CTRL1_REG=0x%x\n",
               (unsigned)mac_debug_read_word((DR_REG_BB_BASE + 0x6cu)));

    return (uint32_t)phy_printf("WDEVAHBRG_LO_REG=0x%x\n",
                                (unsigned)mac_debug_read_word(0x60033c60u));
}
