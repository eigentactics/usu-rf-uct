/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t module_test_freq;
extern int phy_printf(const char *, ...);
extern void module_test_print(void);
extern void ate_rxdc_remain_check(uint32_t);
extern uint32_t get_module_test_chan(void);
extern void ate_txframe_dut(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t module_test_func_local(void)
{
    phy_printf("\n\nMODULE_TEST START!!!\n\n");
    module_test_print();
    ate_rxdc_remain_check(1);
    phy_printf("\n\nMODULE_ANA TEST EDN!!!\n");

    uint8_t channel = (uint8_t)get_module_test_chan();
    uint16_t frequency = module_test_freq;
    ate_txframe_dut(0, channel, frequency, 0, 1);

    return (uint32_t)phy_printf("\n\nMODULE_TEST EDN!!!\n\n");
}
