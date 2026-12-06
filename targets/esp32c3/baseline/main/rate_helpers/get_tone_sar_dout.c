/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void pwdet_tone_start(void);

uint32_t get_tone_sar_dout(uint32_t count)
{
    typedef void (*sar_read_fn)(uint16_t *);
    _Alignas(16) uint16_t sar_data[14];
    uint32_t sum = 0;
    uint8_t i = 0;

    while ((uint32_t)i != count) {
        pwdet_tone_start();
        sar_read_fn read_sar = (sar_read_fn)g_phyFuns->read_sar_dout;
        i = (uint8_t)(i + 1u);
        read_sar(sar_data);
        sum += sar_data[1];
    }

    /* RV32 DIVU returns all ones for a zero divisor. */
    return i == 0 ? UINT16_MAX : (uint16_t)(sum / (uint32_t)i);
}
