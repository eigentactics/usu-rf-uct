/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t get_power_db(uint32_t);
extern void stop_tx_tone(uint32_t);

uint32_t meas_tone_pwr_db(uint32_t tone, uint32_t step, uint32_t power_arg)
{
    uint32_t sum = 0;

    start_tx_tone_step(1, step, tone & UINT32_C(0xff), 0, 0, 0);
    for (unsigned int i = 0; i < 4; ++i)
        sum = (sum + get_power_db(power_arg)) & UINT32_C(0xffff);
    stop_tx_tone(1);

    int32_t signed_sum = (int32_t)sum;
    if (sum >= UINT32_C(0x8000))
        signed_sum -= INT32_C(0x10000);

    return (uint32_t)((signed_sum + 4) / 8);
}
