/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

typedef void (*i2c_write_mask_fn)(uint8_t, uint8_t, uint8_t,
                                 uint8_t, uint8_t, uint8_t);
typedef uint32_t (*i2c_write_fn)(uint8_t, uint8_t, uint8_t, uint8_t);

uint32_t rom_set_txcap_reg(uint32_t table_addr, uint32_t setting)
{
    const volatile uint8_t *table =
        (const volatile uint8_t *)(uintptr_t)table_addr;
    const unsigned column = setting <= 3u ? 0u : (setting <= 8u ? 1u : 2u);
    uint8_t selected[3];

    for (unsigned i = 0; i < 3u; ++i) {
        uint8_t row[3];
        row[0] = table[i];
        row[1] = table[i + 3u];
        row[2] = table[i + 6u];
        selected[i] = row[column];
    }

    i2c_write_mask_fn write_mask = (i2c_write_mask_fn)g_phyFuns->i2c_write_mask;
    write_mask(107u, 0u, 1u, 3u, 0u, selected[0]);

    uint8_t packed = (uint8_t)(((uint32_t)selected[2] << 4) | selected[1]);
    i2c_write_fn write_reg = (i2c_write_fn)g_phyFuns->i2c_write;
    return write_reg(107u, 0u, 2u, packed);
}
