/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t cs_bt_pwr_tbl_lvl2idx_fpga[];

uint32_t bt_controller_txpwr_level_2_index(uint32_t mode, uint32_t level)
{
    if (level > 15u) {
        typedef void (*platform_assert_fn)(uint32_t, const char *, uint32_t);
        ((platform_assert_fn)r_plf_funcs_p[2])(0u, "rf_txpwr.c", 145u);
    }

    uint8_t index = (uint8_t)level;
    if ((uint8_t)(mode >> 16) == 1u)
        return index;

    return cs_bt_pwr_tbl_lvl2idx_fpga[index];
}
