/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Simplified from candidates/phy/ram_wifi_get_tx_gain.c (eeba3971c): frame-layout workarounds removed: the frame struct
 * (out-values at retail offsets followed by seven volatile loop-state words); out-values are separate locals, loop
 * state is plain locals. */
/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_tx_gain.o .text.ram_wifi_get_tx_gain. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t get_tx_gain_value(uint32_t prev, int32_t offset, int32_t power, uint8_t *bb, uint16_t *gain,
                                  int16_t *raw, uint32_t a5, uint32_t a6, uint32_t a7, uint32_t n, uint32_t zero);
extern void dig_gain_check(uint16_t *gain, int16_t *dig);
extern int phy_printf(const char *fmt, ...);

typedef uint32_t (*off_fn)(uint32_t, uint32_t);

/* For each of the 14 rate entries: target power from powers[i] adjusted by the two offsets, through
 * get_tx_gain_value (chained: each call gets the previous call's result), optional digital-gain check,
 * results to dig_out[i], gain_out[i], bb_out[i], and an optional trace line.  Always returns 14. */
uint32_t ram_wifi_get_tx_gain(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3, uint32_t arg4,
                              uint32_t arg5, uint32_t arg6, uint32_t arg7, uint32_t arg8, uint32_t arg9,
                              uint32_t arg10, uint32_t arg11, uint32_t arg12)
{
    const uint8_t *powers = (const uint8_t *)arg2;
    uint8_t *dig_out = (uint8_t *)arg8;
    uint16_t *gain_out = (uint16_t *)arg9;
    uint8_t *bb_out = (uint8_t *)arg10;
    uint16_t corr;
    uint32_t i;
    uint16_t gain;
    int16_t dig, raw;
    uint8_t bb;
    uint32_t prev = 0;
    int32_t neg;
    uint8_t trace = (uint8_t)arg12;
    int32_t add = (int8_t)(uint8_t)arg4;
    int32_t sub = (int8_t)(uint8_t)arg3;

    (void)arg11;
    corr = (uint16_t)(int8_t)SLOT(0xfc, off_fn)(arg1, (uint8_t)arg0);
    neg = (int16_t)(-corr);
    for (i = 0; i != 14; i++) {
        int32_t power = add + ((int8_t)powers[i] - sub);

        prev = get_tx_gain_value(prev, neg, power, &bb, &gain, &raw, arg5, arg6, arg7, 18, 0);
        dig = (int16_t)((uint16_t)raw - corr);
        if (dig > 0)
            dig_gain_check(&gain, &dig);
        dig_out[i] = (uint8_t)dig;
        gain_out[i] = gain;
        bb_out[i] = bb;
        if (trace != 0)
            phy_printf("%d,0x%x,0x%x,%d, %d, power=%d, %d\n", i, bb, gain_out[i], (int8_t)dig_out[i], raw,
                       (int8_t)powers[i], power);
    }
    return 14;
}
