/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void ram2_rfpll_cap_track(uint32_t);
extern void rom_bt_track_tx_power(uint32_t, uint32_t);
extern void rom_wifi_track_tx_power(uint32_t, uint32_t);
extern void rfcal_track(uint32_t);
extern void rom1_tsens_temp_read(void);

typedef uint32_t (*track_begin_fn)(uint32_t, uint32_t);
typedef uint32_t (*track_end_fn)(uint32_t);

uint32_t phy_param_track_tot(uint32_t wifi, uint32_t bt)
{
    const volatile uint8_t *param = PHY_PARAM_BYTES;
    uint32_t state = ((track_begin_fn)g_phyFuns->enter_critical_phy)(wifi, bt);
    uint32_t skip = param[796];
    skip |= param[795];

    if (skip == 0) {
        if (param[156] != 0)
            ram2_rfpll_cap_track(param[155]);

        if (bt != 0 && param[offsetof(struct phy_param, bt_power_track)] != 0)
            rom_bt_track_tx_power(1, param[155]);

        if (wifi != 0) {
            rom_wifi_track_tx_power(1, param[155]);
            if (param[534] != 0)
                rfcal_track(param[155]);
        }

        rom1_tsens_temp_read();
    }

    return ((track_end_fn)g_phyFuns->exit_critical_phy)(state);
}
