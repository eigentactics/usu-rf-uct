/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"

extern uint32_t wr_rf_freq_mem(uint32_t index, uint32_t *words);

typedef uint32_t (*freq_read_fn)(uint32_t address);

/* The binary uses the incoming a0 although callers declare no arguments. */
uint32_t write_freq_mem_all(uint32_t address)
{
    volatile uint32_t *const flags = &phy_param.param_flag;
    uint32_t words[3];
    uint32_t result = address;

    if ((*flags & UINT32_C(0x30)) != UINT32_C(0x20))
        return result;

    for (uint32_t index = 0; index < 85; ++index) {
        freq_read_fn read_word = (freq_read_fn)g_phyFuns->phy_byte_to_word;
        words[0] = read_word(address);

        read_word = (freq_read_fn)g_phyFuns->phy_byte_to_word;
        words[1] = read_word(address + UINT32_C(4));
        address += UINT32_C(8);

        words[2] = 0;
        result = wr_rf_freq_mem(index, words);
    }

    *flags = *flags | UINT32_C(0x10);
    return result;
}
