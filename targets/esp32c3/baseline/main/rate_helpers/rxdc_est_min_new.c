/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

/*
 * Byte view of phy_param bound to the same symbol: reading the struct object
 * here perturbs the -Os register allocation of this loop.
 */
extern uint8_t phy_param_bytes[sizeof(struct phy_param)] __asm__("phy_param");

typedef uint32_t (*rxdc_measure_fn)(uint32_t, uint32_t, uint32_t *);

uint32_t rxdc_est_min_new(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    volatile uint32_t *out = (volatile uint32_t *)(uintptr_t)arg2;
    uint32_t sample[3];
    int32_t best = 100;
    uint32_t result;

    (void)arg1;

    for (unsigned attempt = 0; attempt < 8; ++attempt) {
        rxdc_measure_fn measure = (rxdc_measure_fn)g_phyFuns->dc_iq_est;
        result = measure(1, arg0, sample);

        uint32_t raw_score = sample[2];
        int32_t score = (int32_t)raw_score;

        if (score < best &&
            ((phy_param_bytes[838] == 0 && phy_param_bytes[839] == 0) ||
             phy_param_bytes[offsetof(struct phy_param, rx_sat)] == 1)) {
            uint32_t first = sample[0];
            out[2] = raw_score;
            best = score;
            out[0] = first;
            out[1] = sample[1];
        }

        if (best <= 47 && (attempt > 1 || best <= 35))
            return result;
    }

    out[2] = 56;
    out[0] = 0;
    out[1] = 0;
    return result;
}
