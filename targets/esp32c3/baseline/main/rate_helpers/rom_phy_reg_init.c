/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void rom_wifi_agc_sat_gain(uint32_t);
extern void rom_phy_ant_init(void);
extern void rom_bt_filter_reg(void);

typedef void (*phy_call0_t)(void);
typedef void (*phy_call1_t)(uint32_t);
typedef void (*phy_call2_t)(uint32_t, uint32_t);
typedef uint32_t (*phy_result_t)(void);

uint32_t rom_phy_reg_init(void)
{
    ((phy_call0_t)g_phyFuns->iq_corr_enable)();
    ((phy_call2_t)g_phyFuns->agc_reg_init)(PHY_PARAM_BYTES[502], PHY_PARAM_BYTES[501]);

    uint32_t sat_gain = (uint32_t)PHY_PARAM_BYTES[212]
                      | ((uint32_t)PHY_PARAM_BYTES[213] << 8)
                      | ((uint32_t)PHY_PARAM_BYTES[214] << 16)
                      | ((uint32_t)PHY_PARAM_BYTES[215] << 24);
    rom_wifi_agc_sat_gain(sat_gain);

    ((phy_call0_t)g_phyFuns->bb_reg_init)();
    ((phy_call0_t)g_phyFuns->bb_wdg_cfg)();
    ((phy_call0_t)g_phyFuns->tx_paon_set)();
    ((phy_call1_t)g_phyFuns->phy_set_bbfreq_init)(1);
    ((phy_call0_t)g_phyFuns->tx_pwctrl_bg_init)();
    ((phy_call0_t)g_phyFuns->noise_floor_auto_set)();

    rom_phy_ant_init();
    rom_bt_filter_reg();

    return ((phy_result_t)g_phyFuns->mac_enable_bb)();
}
