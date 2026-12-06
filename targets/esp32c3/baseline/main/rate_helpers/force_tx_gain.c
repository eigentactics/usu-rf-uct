/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern uint8_t phy_tx_pwr_track_en;

extern void ram1_wifi_set_tx_gain(uint32_t, uint32_t);
extern void rom_set_tx_gain_mem(uint32_t, uint32_t, uint8_t *,
                               uint16_t *, uint8_t *, uint8_t *);
extern void rom1_wifi_tx_dig_gain(uint8_t *);
extern uint32_t force_ble_tx_gain(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t force_tx_gain(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    volatile uint8_t *const param = phy_param;
    volatile uint8_t *const track = &phy_tx_pwr_track_en;

    if (a3 != 0) {
        uint8_t gain = param[498];
        param[153] = 0;
        *track = 1;
        ram1_wifi_set_tx_gain(gain, 1);
    } else {
        struct {
            uint8_t gain[14];
            uint8_t pad0[2];
            uint8_t digital[14];
            uint8_t pad1[2];
            uint16_t gain_words[14];
        } table;

        *track = 0;
        param[153] = 1;

        for (unsigned i = 0; i < 14; ++i) {
            table.gain[i] = (uint8_t)a0;
            table.gain_words[i] = (uint16_t)a1;
            table.digital[i] = (uint8_t)a2;
        }

        rom_set_tx_gain_mem(0, 14, table.gain, table.gain_words,
                            phy_param + 292, phy_param + 332);
        rom1_wifi_tx_dig_gain(table.digital);
    }

    return force_ble_tx_gain(a0, a1, a2, a3);
}
