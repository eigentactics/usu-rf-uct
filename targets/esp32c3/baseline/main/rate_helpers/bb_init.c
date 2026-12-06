/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern uint32_t phy_set_pwdet_power(uint32_t enable);
extern void rf_cal_level_check(void);
extern void txcal_gain_check(void);
extern void set_pbus_mem(void);
extern void txdc_cal_init(void *data, uint32_t arg1, uint32_t arg2,
                          uint32_t arg3);
extern void pwdet_code_cal(void);
extern void tx_cap_init(void);
extern void freq_i2c_data_write(void);
extern void txpwr_offset(uint32_t arg);
extern void tx_pwctrl_init(uint32_t arg);
extern void txiq_cal_init(void);
extern void bt_tx_gain_init(void);
extern void rom1_tsens_temp_read(void);
extern void phy_rx_table_init(void);
extern void rfrx_sat_rst(uint32_t arg);
extern void phy_check_rx_sat(void);
extern void set_rx_gain_table(uint32_t arg0, uint32_t arg1);
extern void rom_phy_reg_init(void);
extern void rx_11b_opt(uint32_t enable);
extern void chip_v7_set_chan(uint32_t channel, uint32_t arg1);
extern uint32_t phy_wifi_enable_set(uint32_t enable);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void (*rom_init_fn)(void);

uint32_t bb_init(void)
{
    volatile alias_u32 *const flags =
        (volatile alias_u32 *)&phy_param.param_flag;

    phy_set_pwdet_power(1);
    rf_cal_level_check();
    txcal_gain_check();

    if ((*flags & UINT32_C(0x10000)) == 0) {
        set_pbus_mem();
        *flags |= UINT32_C(0x10000);
    }

    if ((*flags & UINT32_C(0x80000)) == 0) {
        txdc_cal_init(phy_param.txdc, 15, 32, 0);
        *flags |= UINT32_C(0x80000);
    }

    pwdet_code_cal();
    tx_cap_init();
    freq_i2c_data_write();
    txpwr_offset(0);
    tx_pwctrl_init(0);
    txiq_cal_init();

    ((rom_init_fn)g_phyFuns->write_txrate_power_offset)();
    bt_tx_gain_init();
    rom1_tsens_temp_read();
    phy_rx_table_init();
    rfrx_sat_rst(0);
    phy_check_rx_sat();
    set_rx_gain_table(UINT32_C(0x985), 0);
    rfrx_sat_rst(1);
    rom_phy_reg_init();
    rx_11b_opt(1);
    ((rom_init_fn)g_phyFuns->enable_agc)();

    *(volatile alias_u16 *)(PHY_PARAM_BYTES + 356) = UINT16_C(0xfe80);
    *(volatile alias_u16 *)(PHY_PARAM_BYTES + 504) = UINT16_C(0xfe80);
    chip_v7_set_chan(11, 0);

    uint32_t result = phy_set_pwdet_power(0);
    if (phy_param.combo_module != 0)
        return phy_wifi_enable_set(0);

    return result;
}
