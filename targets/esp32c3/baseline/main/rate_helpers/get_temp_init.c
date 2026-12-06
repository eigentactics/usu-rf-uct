/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "phy/phy_param.h"
extern uint32_t rom1_tsens_temp_read(uint32_t, uint32_t);

#define OFF(field) offsetof(struct phy_param, field)

typedef uint16_t phy_halfword __attribute__((__may_alias__));

static inline uint16_t phy_load16(unsigned offset)
{
    return *(const volatile phy_halfword *)(PHY_PARAM_BYTES + offset);
}

static inline void phy_store16(unsigned offset, uint16_t value)
{
    *(volatile phy_halfword *)(PHY_PARAM_BYTES + offset) = value;
}

uint32_t get_temp_init(uint32_t arg0, uint32_t arg1)
{
    uint32_t result = rom1_tsens_temp_read(arg0, arg1);

    if (((const volatile uint8_t *)PHY_PARAM_BYTES)[516] == 17)
        phy_store16(OFF(temp_code_init), phy_load16(524));
    else if (arg1 != 0)
        phy_store16(OFF(temp_code_init), phy_load16(OFF(temp_code)));

    if (arg0 != 0)
        phy_store16(530, phy_load16(OFF(temp_code)));

    phy_store16(150, phy_load16(OFF(temp_code_init)));

    uint16_t value = phy_load16(530);
    phy_store16(OFF(pll_track_temp_code), value);
    phy_store16(OFF(cal_temp_code), value);

    return result;
}
