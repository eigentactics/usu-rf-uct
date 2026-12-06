/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Simplified from candidates/phy/ram_bt_get_tx_gain.c (eeba3971c): frame-layout workarounds removed: the struct holding
 * the three out-values and the previous result at retail frame offsets; each is its own local. */
/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_tx_gain.o .text.ram_bt_get_tx_gain.  The C3 reconstruction
 * (rom1_bt_get_tx_gain_new) was a structural hint only. */
#include <stdint.h>

extern void **g_phyFuns;
extern int phy_printf(const char *format, ...);
extern uint32_t get_tx_gain_value(uint32_t prev, int32_t cal, int32_t power, uint8_t *code,
                                  uint16_t *aux, int16_t *gain, uint32_t a, uint32_t b,
                                  uint32_t c, int32_t max, int32_t min);

#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef int32_t (*limit_fn)(int32_t value, int32_t hi, int32_t lo);

/* The retail body never writes a2, so the result register still holds the first argument. */
uint32_t ram_bt_get_tx_gain(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4,
                            uint32_t a5, uint32_t a6, uint32_t a7, uint32_t start,
                            uint32_t step, uint32_t debug)
{
    const uint8_t *params = (const uint8_t *)a0;
    uint8_t *gain_out = (uint8_t *)a6;
    uint8_t *code_out = (uint8_t *)a7;
    uint8_t start8 = (uint8_t)start;
    uint16_t increment = (uint16_t)((int8_t)step * 4);
    uint8_t dbg = (uint8_t)debug;
    int32_t delta = (int8_t)a2 - (int8_t)a1;
    uint16_t setting = 0;
    uint16_t aux;
    int16_t gain;
    uint8_t code;
    uint32_t prev = 0;
    uint32_t i;

    for (i = 0; i != 16; i++) {
        int32_t limited = SLOT(40, limit_fn)((int16_t)(setting + (int8_t)start8), 80, -96);
        uint16_t cal = (uint16_t)(int8_t)params[1];
        int16_t power = (int16_t)(delta + limited);
        int16_t d;

        prev = get_tx_gain_value(prev, (int16_t)-cal, power, &code, &aux, &gain,
                                 a3, a4, a5, 14, -8);
        d = (int16_t)((uint16_t)gain - cal);
        if (d < -64)
            d = -64;
        *code_out = code;
        gain_out[i] = (uint8_t)d;
        if (dbg)
            phy_printf("%d,0x%x,%d, %d, power=%d, %d\n", i, *code_out, (int8_t)d,
                       (int16_t)gain, (int16_t)limited, power);
        setting = (uint16_t)(setting + increment);
        code_out++;
    }
    return a0;
}
