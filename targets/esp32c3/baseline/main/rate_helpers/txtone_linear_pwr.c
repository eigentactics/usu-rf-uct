/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t get_tone_sar_dout(uint32_t);
extern void get_sar_sig_ref(uint32_t, int16_t *, int16_t *);

uint32_t txtone_linear_pwr(void)
{
    struct {
        int16_t signal;
        int16_t reference;
    } sample;
    uint32_t sum = 0;

    for (unsigned i = 0; i < 2; ++i) {
        uint32_t tone = get_tone_sar_dout(2);
        get_sar_sig_ref(tone, &sample.signal, &sample.reference);

        if (sample.reference == 0)
            sample.reference = 1;

        int32_t ratio = ((int32_t)sample.signal * 1024) / sample.reference;
        sum = (sum + (uint32_t)ratio) & UINT32_C(0xffff);
    }

    return (sum ^ UINT32_C(0x8000)) - UINT32_C(0x8000);
}
