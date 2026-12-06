/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t get_tone_sar_dout(uint32_t);
extern uint32_t stop_tx_tone(uint32_t);

typedef void (*txcap_write_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);

uint32_t rfcal_txcap(uint32_t arg0, uint32_t arg1,
                     uint32_t debug, uint32_t output_addr)
{
    static const uint8_t initial_caps[] = {15, 15, 7};
    volatile uint8_t *output = (volatile uint8_t *)(uintptr_t)output_addr;

    start_tx_tone_step(1, arg0, arg1, 0, 0, 0);

    for (int field = 0; field < 3; ++field) {
        const uint32_t reg = field == 0 ? 1u : 2u;
        const uint32_t msb = field == 2 ? 7u : 3u;
        const uint32_t lsb = field == 2 ? 4u : 0u;
        int best = 0;

        *output = initial_caps[field];
        for (int cap = initial_caps[field]; cap >= 0; --cap) {
            txcap_write_fn write_field = (txcap_write_fn)g_phyFuns->i2c_write_mask;
            write_field(107, 0, reg, msb, lsb, (uint32_t)cap);

            uint32_t raw = get_tone_sar_dout(1) & 0xffffu;
            int sample = (int)raw;
            if (raw >= 0x8000u)
                sample -= 0x10000;

            if (debug)
                phy_printf("%d, %d; ", cap, sample);

            if (sample > best) {
                *output = (uint8_t)cap;
                best = sample;
            } else if (best - sample > 20 && cap < (int)*output) {
                break;
            }
        }

        if (debug)
            phy_printf("reg_i=%d, indata=%d\n", field, (int)*output);

        txcap_write_fn write_field = (txcap_write_fn)g_phyFuns->i2c_write_mask;
        write_field(107, 0, reg, msb, lsb, *output);
        ++output;
    }

    return stop_tx_tone(1);
}
