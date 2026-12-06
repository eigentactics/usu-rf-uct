/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void rom_phy_bbpll_cal(uint32_t);
extern void bias_reg_set(uint32_t);
extern void i2c_bbpll_set(void);
extern void phy_freq_module_resetn(void);
extern void rom2_tsens_read_init1(uint32_t, uint32_t);
extern void ram1_fe_i2c_reg_renew(void);
extern void phy_get_i2c_data(void);
extern void rom1_phy_i2c_init1(void);
extern void rc_cal(void);
extern void phy_i2c_init2(void);
extern uint32_t set_chan_freq_hw_init(uint32_t, uint32_t);

typedef void (*phy_init_fn)(void);
typedef void (*phy_init_bytes_fn)(uint8_t *);

uint32_t rf_init(void)
{
    rom_phy_bbpll_cal(1);
    bias_reg_set(phy_param.current_level);
    ((phy_init_fn)g_phyFuns->open_i2c_xpd)();
    i2c_bbpll_set();
    phy_freq_module_resetn();

    ((phy_init_fn)g_phyFuns->i2cmst_reg_init)();
    ((phy_init_fn)g_phyFuns->fe_reg_init)();
    rom2_tsens_read_init1(0, phy_param.tsens_dac_index);
    ((phy_init_fn)g_phyFuns->tx_pwctrl_bg_init)();
    ram1_fe_i2c_reg_renew();

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x110u);
    *reg = *reg & ~UINT32_C(0x300);

    ((phy_init_fn)g_phyFuns->pbus_debugmode)();

    _Alignas(8) uint8_t init_bytes[8] = {0, 1, 0, 1, 0, 1, 0, 1};
    ((phy_init_bytes_fn)g_phyFuns->pbus_set_dco)(init_bytes);
    ((phy_init_fn)g_phyFuns->pbus_xpd_tx_off)();
    ((phy_init_fn)g_phyFuns->pbus_xpd_rx_off)();
    ((phy_init_fn)g_phyFuns->pbus_workmode)();

    phy_get_i2c_data();
    rom1_phy_i2c_init1();
    rc_cal();
    phy_i2c_init2();
    return set_chan_freq_hw_init(2, 4);
}
