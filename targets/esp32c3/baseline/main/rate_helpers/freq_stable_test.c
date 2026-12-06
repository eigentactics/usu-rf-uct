/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void force_txon_mode(uint32_t, uint32_t, uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern void set_chan_freq_sw_start(uint32_t, uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern uint32_t GetStopCmd(void);

uint32_t freq_stable_test(void)
{
    uint32_t status;

    do {
        force_txon_mode(1, 0, 10);
        start_tx_tone_step(1, 128, 60, 0, 0, 0);
        set_chan_freq_sw_start(12, 0, 0);
        ets_delay_us(60);

        start_tx_tone_step(0, 128, 60, 0, 0, 0);
        force_txon_mode(0, 0, 10);
        set_chan_freq_sw_start(84, 0, 0);
        ets_delay_us(60);

        status = GetStopCmd();
    } while (status != 0);

    return status;
}
