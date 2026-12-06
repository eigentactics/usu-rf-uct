/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint8_t phy_param[844];

extern void phy_set_freq(uint32_t, uint32_t);
extern void force_rx_gain(uint32_t, uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern uint32_t phy_corr_pwr_sum(uint32_t);
extern int phy_printf(const char *, ...);
extern uint32_t chip_v7_set_chan(int32_t, int32_t);

typedef void (*phy_reg_write_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_reg_read_fn)(uint32_t, uint32_t, uint32_t);

uint32_t phy_2480m_opt(uint32_t print_result)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60006110u;
    uint32_t power[2];

    phy_set_freq(2485, 0);
    force_rx_gain(1, 65, 0);

    for (uint32_t i = 0; i < 2; ++i) {
        ((phy_reg_write_fn)g_phyFuns[444 / 4])(102, 0, 4, 3, 2, i + 2);
        ets_delay_us(20);

        *reg = (*reg & ~UINT32_C(0x300)) | UINT32_C(0x200);
        ets_delay_us(20);

        *reg = *reg & ~UINT32_C(0x300);
        ets_delay_us(20);

        power[i] = phy_corr_pwr_sum(128);
    }

    int setting = power[0] < power[1] ? 2 : 3;
    ((phy_reg_write_fn)g_phyFuns[444 / 4])(102, 0, 4, 3, 2, (uint32_t)setting);
    phy_param[793] = (uint8_t)((phy_reg_read_fn)g_phyFuns[428 / 4])(102, 0, 4);

    if (print_result != 0)
        phy_printf("%d,%d,%d\n", setting, (int32_t)power[0], (int32_t)power[1]);

    force_rx_gain(0, 65, 0);

    int32_t arg1 = (int8_t)phy_param[500];
    int32_t arg0 = (int8_t)phy_param[498];
    return chip_v7_set_chan(arg0, arg1);
}
