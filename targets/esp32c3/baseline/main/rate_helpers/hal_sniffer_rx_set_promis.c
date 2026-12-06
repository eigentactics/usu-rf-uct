/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"
#include "pp/mac_regs.h"

void hal_sniffer_rx_set_promis(uint32_t mode, uint32_t enable, uint32_t mask)
{
    uint32_t value;

    if (mode == 0u) {
        /* MAC interrupt enable bit 2 (which event it gates is not yet
           recovered; hal_init() leaves it clear). */
        volatile uint32_t *const reg =
            &WIFI_MAC_REG32(WIFI_MAC_INT_ENA_REG);

        value = *reg;
        *reg = enable ? (value | 4u) : (value & ~4u);
        return;
    }

    if (mode != 1u)
        return;

    volatile uint32_t *const reg_100 =
        &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_MASK_SET_REG);
    volatile uint32_t *const reg_104 =
        &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_MASK_CLEAR_REG);
    volatile uint32_t *const reg_10c =
        &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_MASK_CTRL_REG);

    value = *reg_10c;
    *reg_10c = value & 0xffffu;

    if (enable) {
        value = *reg_10c;
        *reg_10c = value | mask;

        value = *reg_100;
        *reg_100 = value | mask;
    } else {
        value = *reg_100;
        *reg_100 = value & ~mask;

        value = *reg_104;
        *reg_104 = value & ~mask;

        mask = 0x05000000u;
        value = *reg_100;
        *reg_100 = value | mask;
    }

    value = *reg_104;
    *reg_104 = value | mask;
}
