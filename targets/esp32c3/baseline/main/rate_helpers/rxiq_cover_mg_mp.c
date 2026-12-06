/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t rxiq_set_reg(int32_t value, uint32_t selector);
extern void rxiq_get_mis(uint32_t channel, uint8_t *measurement,
                         uint32_t mode);

typedef void (*rxiq_start_fn)(uint32_t, uint32_t);
typedef void (*rxiq_stop_fn)(uint32_t);

static int32_t rxiq_signed_byte(uint32_t value)
{
    return (int32_t)((value & UINT32_C(0xff)) ^ UINT32_C(0x80)) - 128;
}

static int32_t rxiq_clamp(int32_t value)
{
    if (value < -31)
        return -31;
    if (value > 31)
        return 31;
    return value;
}

uint32_t rxiq_cover_mg_mp(uint32_t channel, uint32_t mg_address,
                          uint32_t mp_address, uint32_t mode)
{
    const uint32_t mask =
        (uint16_t)(UINT32_C(1) << (channel & UINT32_C(31)));
    int32_t mg = 0;
    int32_t mp = 0;
    _Alignas(4) uint8_t measurement[2];

    for (unsigned pass = 0; pass < 2; ++pass) {
        uint32_t phase = (uint32_t)mp;
        uint32_t correction =
            ((phase * phase + UINT32_C(128)) >> 8) & UINT32_C(0xff);

        uint32_t gain_reg =
            rxiq_set_reg(rxiq_signed_byte((uint32_t)mg - correction), 1);
        uint32_t phase_reg = rxiq_set_reg(mp, 0);

        ((rxiq_start_fn)g_phyFuns->iq_est_enable)(1, mask);
        rxiq_get_mis(channel, measurement, mode);

        uint32_t measured_gain = measurement[0];
        uint32_t next_phase = phase_reg - measurement[1];
        uint32_t next_gain = gain_reg + measured_gain + correction;

        /* The RV32 call site leaves the first measurement byte in a0. */
        ((rxiq_stop_fn)g_phyFuns->iq_est_disable)(measured_gain);

        mg = rxiq_signed_byte(next_gain);
        mp = rxiq_signed_byte(next_phase);
    }

    mg = rxiq_clamp(mg);
    mp = rxiq_clamp(mp);
    (void)rxiq_set_reg(mg, 1);
    uint32_t result = rxiq_set_reg(mp, 0);

    *(uint8_t *)(uintptr_t)mg_address = (uint8_t)mg;
    *(uint8_t *)(uintptr_t)mp_address = (uint8_t)mp;
    return result;
}
