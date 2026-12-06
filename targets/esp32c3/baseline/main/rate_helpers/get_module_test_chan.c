/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t dut_rx_test_num;
extern uint16_t module_test_freq;
extern void **g_phyFuns;

uint32_t get_module_test_chan(void)
{
    if ((uint16_t)(dut_rx_test_num - 1) > 7)
        dut_rx_test_num = 8;

    if ((uint16_t)(module_test_freq - 2380) > 140)
        module_test_freq = 2380;

    uint32_t best_chan = 1;
    int16_t best_score = 0;
    int32_t chan_freq = 2412;

    for (uint32_t chan = 1; chan <= 13; ++chan, chan_freq += 5) {
        int32_t (*score_freq)(int32_t) =
            (int32_t (*)(int32_t))g_phyFuns[64];
        int32_t offset = chan_freq - (int16_t)module_test_freq;
        int16_t score = (int16_t)score_freq(offset);

        if (chan == 1 || score < best_score) {
            best_score = score;
            best_chan = chan;
        }
    }

    return best_chan;
}
