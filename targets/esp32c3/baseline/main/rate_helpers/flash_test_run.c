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

extern uint32_t spi_flash_op(uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t, uint32_t);

uint32_t flash_test_run(uint32_t arg)
{
    if (!flash_test_enable || flash_mode_sel != 1u)
        return arg;

    (void)spi_flash_op(0u, 0x00130000u, arg,
                       flash_clk, flash_clk_drv, flash_data_drv);

    return spi_flash_op(1u, 0x00130000u, arg,
                        flash_clk, flash_clk_drv, flash_data_drv);
}
