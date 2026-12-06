/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void force_txrx_off(uint32_t);
extern void set_channel_rfpll_freq(uint32_t, uint32_t, int32_t);
extern void chip_v7_set_chan_misc(uint32_t);
extern void get_txcap_data(void);
extern void chan14_mic_cfg(uint32_t);
extern void phy_11p_set(uint32_t, uint32_t);

typedef uint32_t (*phy_enter_fn)(void);
typedef uint32_t (*phy_leave_fn)(uint32_t);
typedef void (*phy_void_fn)(void);
typedef void (*phy_bandwidth_fn)(uint32_t);
typedef void (*phy_channel_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

uint32_t chip_v7_set_chan(uint32_t channel, uint32_t bandwidth)
{
    uint32_t saved = ((phy_enter_fn)g_phyFuns->enter_critical_phy)();

    PHY_PARAM_BYTES[499] = (uint8_t)(bandwidth != 0);
    PHY_PARAM_BYTES[801] = 1;
    phy_param.channel = (uint8_t)channel;
    PHY_PARAM_BYTES[500] = (uint8_t)bandwidth;

    uint32_t raw = load_le16(PHY_PARAM_BYTES + 224);
    int32_t freq_arg = (int32_t)(raw ^ 0x8000u) - 0x8000;

    ((phy_void_fn)g_phyFuns->disable_wifi_agc)();
    force_txrx_off(1);
    set_channel_rfpll_freq(channel, phy_param.init_data_param[1], freq_arg);
    ((phy_bandwidth_fn)g_phyFuns->bb_bss_cbw40)(bandwidth);

    ((phy_channel_fn)g_phyFuns->spur_coef_cfg)(
        channel, bandwidth, 0, phy_param.init_data_param[1],
        load_le16(PHY_PARAM_BYTES + 284), load_le16(PHY_PARAM_BYTES + 280),
        PHY_PARAM_BYTES[282]);

    chip_v7_set_chan_misc(channel);
    get_txcap_data();

    if (phy_param.chan14_mic_enable != 0)
        chan14_mic_cfg(channel == 14);

    uint32_t mode = phy_param.p11_enable;
    if (mode != 0)
        phy_11p_set(mode, phy_param.p11_mode);

    force_txrx_off(0);
    ((phy_void_fn)g_phyFuns->enable_wifi_agc)();
    return ((phy_leave_fn)g_phyFuns->exit_critical_phy)(saved);
}
