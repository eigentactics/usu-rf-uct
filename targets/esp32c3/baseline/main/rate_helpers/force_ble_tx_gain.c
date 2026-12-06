/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];

extern uint32_t rom1_bt_set_tx_gain(uint32_t);
extern void rom_set_tx_gain_mem(uint32_t, uint32_t, uint8_t *,
                                uint16_t *, uint8_t *, uint8_t *);
extern uint32_t rom_bt_tx_dig_gain(uint8_t *);

uint32_t force_ble_tx_gain(uint32_t gain, uint32_t gain_word,
                           uint32_t digital_gain, uint32_t restore)
{
    volatile uint8_t *const params = phy_param;

    if (restore != 0) {
        params[153] = 0;
        params[157] = 1;
        return rom1_bt_set_tx_gain(0);
    }

    params[153] = 1;
    params[157] = 0;

    _Alignas(16) struct {
        uint8_t gain[16];
        uint8_t digital_gain[16];
        uint16_t gain_word[16];
    } table;

    for (unsigned i = 0; i < 16; ++i) {
        table.gain[i] = (uint8_t)gain;
        table.gain_word[i] = (uint16_t)gain_word;
        table.digital_gain[i] = (uint8_t)digital_gain;
    }

    rom_set_tx_gain_mem(1, 16, table.gain, table.gain_word,
                        phy_param + 386, phy_param + 384);
    return rom_bt_tx_dig_gain(table.digital_gain);
}
