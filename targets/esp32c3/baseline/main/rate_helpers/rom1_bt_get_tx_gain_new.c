/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t rom2_get_tx_gain_value1(int32_t, uint8_t *, uint16_t *,
                                      int16_t *, uint32_t, uint32_t,
                                      uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

/*
 * The disassembly reads the low bytes of three words at entry sp+0,
 * sp+4, and sp+8. These are arguments 9–11 on RV32 ILP32; an ordinary
 * call through the supplied eight-argument prototype does not pass them.
 */
uint32_t rom1_bt_get_tx_gain_new(uint32_t a0, uint32_t a1, uint32_t a2,
                               uint32_t a3, uint32_t a4, uint32_t a5,
                               uint32_t a6, uint32_t a7, uint32_t start,
                               uint32_t step, uint32_t debug)
{
    typedef uint32_t (*limit_fn)(int32_t, int32_t, int32_t);
    const int8_t *params = (const int8_t *)(uintptr_t)a0;
    uint8_t *gain_out = (uint8_t *)(uintptr_t)a6;
    uint8_t *code_out = (uint8_t *)(uintptr_t)a7;
    const uint32_t delta = a2 - a1;
    const int32_t increment = (int32_t)(int8_t)(uint8_t)step * 4;
    uint16_t setting = (uint16_t)(int8_t)(uint8_t)start;
    struct {
        uint8_t pad;
        uint8_t code;
        int16_t gain;
        uint16_t aux;
    } scratch;
    uint32_t result;

    for (int i = 0; i < 16; ++i) {
        limit_fn limit = (limit_fn)g_phyFuns->get_data_sat;
        uint32_t limited = limit((int16_t)setting, 80, -96);
        int32_t power = (int16_t)(uint16_t)(delta + limited);
        int32_t calibration = params[1];

        result = rom2_get_tx_gain_value1(power, &scratch.code, &scratch.aux,
                                       &scratch.gain, a3, a4, a5, 14);

        int32_t raw_gain = scratch.gain;
        code_out[i] = scratch.code;

        int32_t gain = (int16_t)(uint16_t)(raw_gain - calibration);
        if (gain > 24)
            gain = 24;
        if (gain < -64)
            gain = -64;
        gain_out[i] = (uint8_t)gain;

        if ((uint8_t)debug != 0) {
            result = (uint32_t)phy_printf(
                "%d,0x%x,%d, %d, power=%d, %d\n",
                i, (unsigned int)code_out[i], (int)gain, (int)raw_gain,
                (int)(int16_t)(uint16_t)limited, (int)power);
        }

        setting = (uint16_t)(setting + increment);
    }

    return result;
}
