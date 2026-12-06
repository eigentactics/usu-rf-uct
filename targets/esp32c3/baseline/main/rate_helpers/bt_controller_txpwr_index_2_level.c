/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t cs_bt_pwr_tbl_idx2lvl_fpga[];

typedef void (*platform_assert_fn)(uint32_t, const char *, uint32_t);

uint32_t bt_controller_txpwr_index_2_level(uint32_t config, uint32_t index)
{
    if (((config >> 16) & 0xffu) == 1u) {
        if (index > 15u)
            ((platform_assert_fn)r_plf_funcs_p[2])(0u, "rf_txpwr.c", 160u);
        return index;
    }

    if (index > 7u)
        ((platform_assert_fn)r_plf_funcs_p[2])(0u, "rf_txpwr.c", 163u);

    return cs_bt_pwr_tbl_idx2lvl_fpga[index];
}
