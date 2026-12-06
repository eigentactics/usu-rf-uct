/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void txdc_stable_sub(uint32_t mode, int16_t *sample);
extern uint32_t txdc_delta_max(int16_t *sample, int16_t *max_delta);
extern int phy_printf(const char *format, ...);

uint32_t txdc_stable_test(uint32_t print_result)
{
    _Alignas(4) int16_t max_delta[2] = {0, 0};
    _Alignas(4) int16_t samples[2][2];

    txdc_stable_sub(0, samples[0]);
    txdc_delta_max(samples[0], max_delta);

    txdc_stable_sub(1, samples[1]);
    uint32_t result = txdc_delta_max(samples[1], max_delta);

    if (print_result != 0) {
        return (uint32_t)phy_printf("txdc_stable,%d,%d\n",
                                    (int)max_delta[0], (int)max_delta[1]);
    }

    return result;
}
