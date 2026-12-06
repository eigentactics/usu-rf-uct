/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t flash_test_enable;
extern uint32_t flash_mode_sel;
extern uint32_t flash_clk;
extern uint32_t flash_clk_drv;
extern uint32_t flash_data_drv;
extern int phy_printf(const char *, ...);

uint32_t flash_test_init(uint32_t clk_div, uint32_t clk_drv,
                         uint32_t data_drv, uint32_t mode)
{
    flash_test_enable = 1;
    flash_mode_sel = mode;
    flash_clk = clk_div;
    flash_clk_drv = clk_drv;
    flash_data_drv = data_drv;

    return (uint32_t)phy_printf(
        "flash test: enable=%d, clk_div=%d, clk_drv=%d, data_drv=%d, flash_mode=%d\n",
        1, (int)clk_div, (int)clk_drv, (int)data_drv, (int)mode);
}
