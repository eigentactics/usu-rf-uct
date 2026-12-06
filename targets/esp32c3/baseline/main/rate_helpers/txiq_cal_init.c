/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"
extern uint32_t rfcal_txiq(uint32_t, void *, void *, uint32_t, int32_t,
                          uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t txiq_cal_init_impl(uint32_t incoming_a0)
    __asm__("txiq_cal_init_impl") __attribute__((__used__, __noinline__));

static uint32_t txiq_cal_init_impl(uint32_t incoming_a0)
{
    const uint32_t done = UINT32_C(0x4000);
    alias_u32 *const flags = (alias_u32 *)(void *)&phy_param.param_flag;

    if ((*flags & done) != 0)
        return incoming_a0;

    const uint32_t raw = PHY_PARAM_BYTES[216];
    const int32_t level = raw < 128 ? (int32_t)raw : 0;
    const int32_t reduced = level > 20 ? level - 20 : 0;
    _Alignas(8) uint8_t scratch[12];

    (void)rfcal_txiq(0, phy_param.txdc, phy_param.txiq, 128, level, 0);
    const uint32_t result =
        rfcal_txiq(0, scratch, &phy_param.lb_txiq, 128, reduced, 2);

    *flags |= done;
    return result;
}

/* The original early return leaves the incoming a0 unchanged. */
__attribute__((__naked__)) uint32_t txiq_cal_init(void)
{
    __asm__("tail txiq_cal_init_impl");
}
