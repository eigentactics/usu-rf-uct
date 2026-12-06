/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void get_sar_sig_ref(uint16_t, int16_t *, int16_t *);

typedef void (*sar_read_fn)(uint16_t *);
typedef uint32_t (*sar_convert_fn)(int32_t, uint32_t);

static int32_t sar_sign_extend_16(uint32_t x)
{
    return (int32_t)(x & 0x7fffu) - (int32_t)(x & 0x8000u);
}

uint32_t pocket_sar_power(uint32_t channel)
{
    _Alignas(16) struct {
        uint8_t padding[12];
        int16_t signal;
        int16_t reference;
        uint16_t samples[8];
    } scratch;

    ((sar_read_fn)g_phyFuns->read_sar_dout)(scratch.samples);
    get_sar_sig_ref(scratch.samples[1], &scratch.signal, &scratch.reference);

    int32_t adjusted = sar_sign_extend_16((uint32_t)scratch.signal - 40u);
    scratch.signal = (int16_t)adjusted;

    uint32_t signal_power = ((sar_convert_fn)g_phyFuns->linear_to_db)(adjusted, 3u);
    uint32_t reference_power =
        ((sar_convert_fn)g_phyFuns->linear_to_db)(scratch.reference, 3u);

    uint32_t result = signal_power + (channel > 7u ? 8u : 0u)
                    + 252u - reference_power;
    return (uint32_t)sar_sign_extend_16(result);
}
