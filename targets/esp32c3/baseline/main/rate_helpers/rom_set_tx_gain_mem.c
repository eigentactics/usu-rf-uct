/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"


typedef uint32_t (*tx_gain_lookup_fn)(uint32_t);
typedef uint32_t (*tx_gain_write_fn)(uint32_t, uint32_t, uint32_t);

uint32_t rom_set_tx_gain_mem(uint32_t mode, uint32_t count,
                             uint32_t byte_table, uint32_t gain_table,
                             uint32_t entry_table, uint32_t high_word)
{
    uint32_t reg = *(volatile uint32_t *)(uintptr_t)DR_REG_FE_BASE;
    uint32_t base = (uint8_t)((reg >> 18) + (mode != 0u ? 16u : 0u));
    uint32_t result = mode;

    for (uint32_t i = 0; i != count; ++i) {
        struct phy_funcs *dispatch = g_phyFuns;
        uint32_t gain;
        uint32_t entry;

        if (mode != 0u) {
            gain = *(const uint16_t *)(uintptr_t)gain_table;
            entry = ((tx_gain_lookup_fn)dispatch->bt_bb_to_index)(gain);
        } else {
            gain = *(const uint16_t *)(uintptr_t)(gain_table + (i << 1));
            entry = (uint16_t)((tx_gain_lookup_fn)dispatch->txbbgain_to_index)(gain);
        }

        uint32_t addr = entry_table + (entry << 3);
        uint32_t w0 = *(const uint16_t *)(uintptr_t)(addr + 0u);
        uint32_t w1 = *(const uint16_t *)(uintptr_t)(addr + 2u);
        uint32_t w2 = *(const uint16_t *)(uintptr_t)(addr + 4u);
        uint32_t w3 = *(const uint16_t *)(uintptr_t)(addr + 6u);
        uint32_t b = *(const uint8_t *)(uintptr_t)(byte_table + i);

        uint32_t arg1 = (w2 << 26) | (w3 << 17) | (b << 10)
                      | (uint8_t)(gain >> 6) | ((gain & 63u) << 3);
        uint32_t arg0 = (w0 << 12) | (w1 << 3) | (w2 >> 6);

        dispatch = g_phyFuns;
        uint32_t hi = *(const uint16_t *)(uintptr_t)high_word;
        result = ((tx_gain_write_fn)dispatch->write_gain_mem)(
            arg0 | (hi << 21), arg1, (uint8_t)(base + i));
    }

    return result;
}
