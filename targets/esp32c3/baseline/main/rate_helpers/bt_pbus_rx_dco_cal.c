/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

typedef uint32_t (*pbus_read_fn)(uint32_t, uint32_t);
typedef void (*pbus_write_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*measure_fn)(uint32_t, void *, int32_t *);
typedef int32_t (*magnitude_fn)(int32_t);

static const uint8_t dco_gain_coarse[6] = {
    0x50, 0x47, 0x3f, 0x38, 0x32, 0x2c
};

static int32_t signed_word(uint32_t bits)
{
    return bits <= INT32_MAX
        ? (int32_t)bits
        : -1 - (int32_t)(UINT32_MAX - bits);
}

static int32_t signed_half(uint32_t bits)
{
    bits &= UINT32_C(0xffff);
    return bits < UINT32_C(0x8000)
        ? (int32_t)bits
        : (int32_t)bits - INT32_C(65536);
}

static int32_t magnitude(int32_t value)
{
    return ((magnitude_fn)g_phyFuns[256 / 4])(value);
}

static int32_t adjust_code(uint16_t code, const int32_t *sample,
                           int32_t previous, uint32_t coarse,
                           unsigned *shift_base, int32_t *last)
{
    int32_t delta_mag =
        magnitude(signed_word((uint32_t)*sample - (uint32_t)previous));
    *last = magnitude(signed_word((uint32_t)*sample * 3u) / 2);
    if (*last < delta_mag)
        ++*shift_base;

    int32_t measured = *sample;
    uint32_t product = (uint32_t)measured * dco_gain_coarse[coarse] * 6u;
    unsigned shift = *shift_base + 2u;
    uint32_t shifted = (product & UINT32_C(0x80000000))
        ? ~(~product >> shift)
        : product >> shift;
    int32_t step = signed_half(shifted);
    if (step == 0)
        step = measured > 0 ? 1 : -1;

    return signed_half((uint32_t)code - (uint32_t)step);
}

static int32_t clamp_code(int32_t code)
{
    return code < 0 ? 0 : code > 1022 ? 1022 : code;
}

uint32_t bt_pbus_rx_dco_cal(void *context, void *codes, uint32_t delay,
                           uint32_t summary, uint32_t verbose)
{
    volatile int16_t *out = codes;
    int32_t sample[6];
    uint32_t config = ((pbus_read_fn)g_phyFuns[464 / 4])(1, 2);
    uint32_t coarse = (config >> 6) & 0xffu;
    unsigned fine = 0;
    for (uint32_t bits = config & 63u; bits != 0; bits >>= 1)
        fine += bits & 1u;

    ((pbus_write_fn)g_phyFuns[460 / 4])(2, 2, 256);
    ((pbus_write_fn)g_phyFuns[460 / 4])(3, 2, 256);

    int32_t threshold = fine <= 2 ? 3 : 5;
    int32_t i_code = out[0];
    int32_t q_code = out[1];
    int32_t previous_i = 0;
    int32_t previous_q = 0;
    int32_t last;
    unsigned iteration = 0;

    for (;;) {
        uint16_t written_i = (uint16_t)i_code;
        uint16_t written_q = (uint16_t)q_code;

        pbus_write_fn write = (pbus_write_fn)g_phyFuns[460 / 4];
        out[0] = (int16_t)i_code;
        write(2, 1, written_i);

        write = (pbus_write_fn)g_phyFuns[460 / 4];
        out[1] = (int16_t)q_code;
        write(3, 1, written_q);

        ets_delay_us(delay);
        ((measure_fn)g_phyFuns[268 / 4])(1, context, sample);

        if (verbose) {
            phy_printf("(%d,%d) ", (int)out[0], (int)out[1]);
            phy_printf("%d,%d ", (int)sample[0], (int)sample[1]);
        }

        last = magnitude(sample[0]);
        if (last <= threshold) {
            last = magnitude(sample[1]);
            if (last <= threshold)
                break;
        }

        if (iteration == 0) {
            previous_i = sample[0];
            previous_q = sample[1];
        }

        unsigned shift_base = fine + 7u;
        last = magnitude(sample[0]);
        if (last > threshold)
            i_code = adjust_code(written_i, &sample[0], previous_i,
                                 coarse, &shift_base, &last);

        last = magnitude(sample[1]);
        if (last > threshold)
            q_code = adjust_code(written_q, &sample[1], previous_q,
                                 coarse, &shift_base, &last);

        i_code = clamp_code(i_code);
        q_code = clamp_code(q_code);
        previous_i = sample[0];
        previous_q = sample[1];

        if (++iteration == 12)
            break;
    }

    if (summary)
        last = phy_printf("stage %d: CGAIN=%d FGAIN=%d, (%d,%d) %d; ",
                          1, (int)fine, (int)coarse,
                          (int)sample[0], (int)sample[1], (int)iteration);
    if (verbose)
        last = phy_printf("\n");
    if (summary)
        last = phy_printf("\n");

    return (uint32_t)last;
}
