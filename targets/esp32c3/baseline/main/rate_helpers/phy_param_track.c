/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t phy_enter_critical(void);
extern void rom1_tsens_temp_read(void);
extern void rom_wifi_track_tx_power(uint32_t, uint32_t);
extern void rom_bt_track_tx_power(uint32_t, uint32_t);
extern uint32_t phy_exit_critical(uint32_t);

uint32_t phy_param_track(uint32_t arg0, uint32_t arg1)
{
    uint32_t saved_state = phy_enter_critical();

    rom1_tsens_temp_read();
    rom_wifi_track_tx_power(arg0, arg1);
    rom_bt_track_tx_power(arg0, arg1);

    return phy_exit_critical(saved_state);
}
