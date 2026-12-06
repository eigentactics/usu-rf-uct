/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* .LANCHOR2 of rf_txpwr.o is cs_bt_pwr_tbl_idx2lvl_fpga and .LC0 its file
   name; the archive rewrite exports both. */
extern const uint8_t cs_bt_pwr_tbl_idx2lvl_fpga[];
extern const char bt_txpwr_lc0[] __asm__("w59_rf_txpwr_LC0");
extern void r_assert_err(const char *condition, const char *file, int line);

uint32_t bt_controller_txpwr_index_2_level(uint32_t arg0, uint32_t index)
{
    if (((arg0 >> 16) & UINT32_C(0xff)) == UINT32_C(1)) {
        if (index > UINT32_C(15))
            r_assert_err(0, bt_txpwr_lc0, 160);

        return index;
    }

    if (index > UINT32_C(7))
        r_assert_err(0, bt_txpwr_lc0, 163);

    return cs_bt_pwr_tbl_idx2lvl_fpga[index];
}
