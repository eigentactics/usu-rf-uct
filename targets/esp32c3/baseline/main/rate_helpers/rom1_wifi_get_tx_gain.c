/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern int phy_printf(const char *, ...);
extern void rom2_get_tx_gain_value1(int32_t, uint8_t *, uint16_t *,
                                    int16_t *, uint32_t, uint32_t,
                                    uint32_t, uint32_t);

static int32_t tx_gain_sign_extend_16(uint32_t value)
{
    value &= UINT32_C(0xffff);
    return (int32_t)(value ^ UINT32_C(0x8000)) - INT32_C(0x8000);
}

static int32_t tx_gain_load_signed_byte(const uint8_t *p)
{
    return (int32_t)(*p ^ UINT32_C(0x80)) - INT32_C(0x80);
}

uint32_t rom1_wifi_get_tx_gain(uint32_t arg0, uint32_t arg1,
                              uint32_t arg2, uint32_t arg3,
                              uint32_t arg4, uint32_t arg5,
                              uint32_t arg6, uint32_t arg7,
                              uint32_t arg8, uint32_t arg9,
                              uint32_t arg10, uint32_t arg11,
                              uint32_t arg12)
{
    typedef uint32_t (*gain_offset_fn)(uint32_t, uint32_t);
    struct {
        uint8_t padding;
        uint8_t gain_byte;
        int16_t measured_gain;
        uint16_t gain_word;
    } gain;

    const uint8_t *input = (const uint8_t *)(uintptr_t)arg2;
    uint8_t *correction_out = (uint8_t *)(uintptr_t)arg8;
    uint16_t *word_out = (uint16_t *)(uintptr_t)arg9;
    uint8_t *byte_out = (uint8_t *)(uintptr_t)arg10;
    const uint8_t debug = (uint8_t)arg12;
    uint32_t result = 0;

    (void)arg11;

    for (int i = 0; i < 14; ++i) {
        gain_offset_fn get_offset = (gain_offset_fn)g_phyFuns->set_chan_cal_interp;
        uint32_t offset = get_offset(arg1, arg0);
        const uint8_t *entry = input + i;
        int32_t target = tx_gain_sign_extend_16(
            (uint32_t)tx_gain_load_signed_byte(entry) - arg3 + arg4);

        rom2_get_tx_gain_value1(target, &gain.gain_byte, &gain.gain_word,
                               &gain.measured_gain, arg5, arg6, arg7, 18);

        int32_t measured = gain.measured_gain;
        word_out[i] = gain.gain_word;
        byte_out[i] = gain.gain_byte;

        int32_t delta = tx_gain_sign_extend_16((uint32_t)measured - offset);
        int32_t correction = delta;
        if (correction > 24)
            correction = 24;
        if (correction < -80)
            correction = -80;
        correction_out[i] = (uint8_t)correction;

        result = (uint32_t)delta;
        if (debug != 0) {
            int32_t input_value = tx_gain_load_signed_byte(entry);
            unsigned int word_value = word_out[i];
            unsigned int byte_value = byte_out[i];

            result = (uint32_t)phy_printf(
                "%d,0x%x,0x%x,%d, %d, power=%d, %d\n",
                i, byte_value, word_value, (int)correction, (int)measured,
                (int)input_value, (int)target);
        }
    }

    return result;
}
