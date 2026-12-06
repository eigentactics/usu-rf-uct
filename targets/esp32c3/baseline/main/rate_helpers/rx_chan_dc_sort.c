/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"


typedef int32_t (*rx_chan_dc_score_fn)(int32_t);

uint32_t rx_chan_dc_sort(uint32_t samples_addr, uint32_t tags_addr)
{
    uint32_t result = samples_addr;
    uint8_t count = 0;

    for (uint32_t lane = 0; lane < 3; ++lane) {
        uint32_t lane_tags = tags_addr + lane;
        uint32_t scan_addr = lane_tags;

        for (uint32_t n = 1; ; ++n, scan_addr += 3) {
            uint8_t tag = *(const volatile uint8_t *)(uintptr_t)scan_addr;
            if (tag == 1)
                count = (uint8_t)(count + 1);
            if ((uint8_t)n == 14)
                break;
        }

        count = (count == 0) ? 2 : 1;

        for (int32_t dst = 0; dst < 14; ++dst) {
            if (*(const volatile uint8_t *)(uintptr_t)
                    (lane_tags + 3u * (uint32_t)dst) == 1)
                continue;

            int32_t best_src = dst;
            int32_t best_score = 20;

            for (int32_t src = 0; src < 14; ++src) {
                uint8_t tag = *(const volatile uint8_t *)(uintptr_t)
                    (lane_tags + 3u * (uint32_t)src);
                result = tag;
                if (tag == count) {
                    rx_chan_dc_score_fn score_fn =
                        (rx_chan_dc_score_fn)g_phyFuns->abs_temp;
                    uint32_t low = (uint32_t)score_fn(dst - src) & 0xffu;
                    int32_t score = low < 128u ? (int32_t)low
                                               : (int32_t)low - 256;
                    result = (uint32_t)score;
                    if (score < best_score) {
                        best_score = score;
                        best_src = src;
                    }
                }
            }

            uint32_t src_addr = samples_addr + 12u * (uint32_t)best_src
                                            + 4u * lane;
            uint32_t dst_addr = samples_addr + 12u * (uint32_t)dst
                                            + 4u * lane;
            uint32_t word = *(const volatile uint32_t *)(uintptr_t)src_addr;
            *(volatile uint32_t *)(uintptr_t)dst_addr = word & 0xffff01ffu;
        }
    }

    return result;
}
