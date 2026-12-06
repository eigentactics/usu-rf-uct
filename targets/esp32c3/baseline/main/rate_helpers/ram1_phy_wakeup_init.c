/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void rom_phy_bbpll_cal(uint32_t);
extern void bias_dreg_i2c_set(uint32_t);
extern void phy_freq_module_resetn(void);
extern void rom2_tsens_read_init1(uint32_t, uint32_t);
extern void ram1_fe_i2c_reg_renew(void);
extern void rom1_wifi_tx_dig_gain(uint8_t *);
extern void rom_bt_tx_dig_gain(uint8_t *);
extern void rom1_phy_i2c_init1(void);
extern void rom_phy_reg_init(void);
extern void rx_11b_opt(uint32_t);
extern void rom_set_chan_reg(uint32_t);
extern void wait_freq_set_busy(void);
extern void phy_i2c_bbtop_wakeup(void);
extern void phy_wifi_enable_set(uint32_t);

typedef void (*phy_call0_t)(void);
typedef void (*phy_call1_t)(uint32_t);
typedef void (*phy_call4_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_result0_t)(void);
typedef uint32_t (*phy_result1_t)(uint32_t);

/* ROM function table offsets are in bytes; RV32 entries are four bytes. */

__attribute__((section(".iram1")))
uint32_t ram1_phy_wakeup_init(void)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x110u);
    uint32_t saved = ((phy_result0_t)g_phyFuns->enter_critical_phy)();

    rom_phy_bbpll_cal(1);
    bias_dreg_i2c_set(1);
    phy_freq_module_resetn();
    ((phy_call0_t)g_phyFuns->phy_dis_hw_set_freq)();
    rom2_tsens_read_init1(0, phy_param.tsens_dac_index);

    *reg = (*reg & ~UINT32_C(0x300)) | UINT32_C(0x200);

    ((phy_call4_t)g_phyFuns->i2c_write)(I2C_BBPLL, I2C_BBPLL_HOSTID, 9, phy_param.bbpll_reg9);
    ((phy_call4_t)g_phyFuns->i2c_write)(I2C_BBPLL, I2C_BBPLL_HOSTID, 10, phy_param.bbpll_reg10);
    ((phy_call0_t)g_phyFuns->set_pbus_reg)();
    ((phy_call0_t)g_phyFuns->fe_reg_init)();
    ram1_fe_i2c_reg_renew();
    ((phy_call0_t)g_phyFuns->write_txrate_power_offset)();
    rom1_wifi_tx_dig_gain(phy_param.wifi_diggain);
    rom_bt_tx_dig_gain(phy_param.bt_diggain);
    ((phy_call0_t)g_phyFuns->fe_txrx_reset)();
    ((phy_call0_t)g_phyFuns->tx_pwctrl_bg_init)();
    ((phy_call0_t)g_phyFuns->open_i2c_xpd)();
    rom1_phy_i2c_init1();
    ((phy_call1_t)g_phyFuns->write_chan_freq)(phy_param.channel);
    rom_phy_reg_init();
    rx_11b_opt(1);
    rom_set_chan_reg(0);
    wait_freq_set_busy();
    phy_i2c_bbtop_wakeup();

    *reg = *reg & ~UINT32_C(0x200);

    ((phy_call0_t)g_phyFuns->enable_agc)();
    ((phy_call0_t)g_phyFuns->phy_en_hw_set_freq)();
    rom_phy_bbpll_cal(0);
    if (phy_param.combo_module != 0)
        phy_wifi_enable_set(0);

    struct phy_funcs *const table = g_phyFuns;
    volatile uint8_t *const state = PHY_PARAM_BYTES;
    state[796] = 0;
    state[795] = 0;

    return ((phy_result1_t)table->exit_critical_phy)(saved);
}
