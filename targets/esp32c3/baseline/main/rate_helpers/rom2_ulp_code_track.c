/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"
extern uint32_t rom2_ulp_ext_code_set(uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

typedef uint32_t (*ulp_limit_fn)(int32_t, int32_t, int32_t);

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static int32_t sign_extend_16(uint32_t value)
{
    value &= UINT32_C(0xffff);
    return (int32_t)(value ^ UINT32_C(0x8000)) - INT32_C(0x8000);
}

uint32_t rom2_ulp_code_track(uint32_t print)
{
    uint32_t current = load_le16((const uint8_t *)&phy_param.pll_track_temp_code);
    uint32_t reference = load_le16(PHY_PARAM_BYTES + 530);
    int32_t delta = sign_extend_16(current - reference);
    int32_t adjustment = delta < 0 ? delta / 6 : delta / 8;

    uint32_t result = ((ulp_limit_fn)g_phyFuns->get_data_sat)(adjustment, 15, -15);
    uint32_t sum = result + (uint32_t)phy_param.ulp_code_init;

    if (sign_extend_16(sum) != (int32_t)phy_param.ulp_code_set) {
        uint8_t code = (uint8_t)sum;
        phy_param.ulp_code_set = code;
        result = rom2_ulp_ext_code_set(0, code);
    }

    if (print != 0) {
        int initial = phy_param.ulp_code_init;
        int setting = phy_param.ulp_code_set;
        return (uint32_t)phy_printf("ulp:set=%d,init=%d\n", setting, initial);
    }

    return result;
}
