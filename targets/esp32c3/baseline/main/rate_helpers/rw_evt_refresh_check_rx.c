/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind;
extern void rw_le_rxundone(uint32_t);
extern int phy_printf(const char *, ...);

static const char rx_log_formats[] = "!\0\0\0@";

static volatile uint32_t *rx_word(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t rw_evt_refresh_check_rx(uint32_t clear_rx_control)
{
    const uint32_t first = 0x3ffb02c0u;
    const uint32_t second = 0x3ffb02d0u;
    uint32_t first_status = 0xdeadu;

    if ((*rx_word(0x60031214u) & 8u) != 0u) {
        *rx_word(0x60031218u) |= 8u;

        for (uint32_t address = 0x3ffb0000u;
             address < 0x3ffb0040u; address += 4u) {
            *rx_word(address) &= ~0x30u;
        }

        if (clear_rx_control != 0u) {
            *rx_word(0x3ffb02a0u) &= ~0x8000u;
            *rx_word(0x3ffb02b0u) &= ~0x8000u;
        }

        *(volatile uint32_t *)&evt_refresh_ind = 1u;
    }

    if ((*rx_word(first) & 0x8000u) != 0u) {
        first_status = (*rx_word(first) >> 16) & 0x37fu;
        rw_le_rxundone(first);
    }

    if ((*rx_word(second) & 0x8000u) != 0u) {
        uint32_t second_status = (*rx_word(second) >> 16) & 0x37fu;
        rw_le_rxundone(second);

        return (uint32_t)phy_printf(
            rx_log_formats + ((first_status == 0u || second_status == 0u) ? 4 : 0));
    }

    if (first_status == 0xdeadu)
        return second;

    return (uint32_t)phy_printf(rx_log_formats + (first_status == 0u ? 4 : 0));
}
