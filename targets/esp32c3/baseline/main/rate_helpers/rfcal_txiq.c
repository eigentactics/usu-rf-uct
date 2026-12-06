/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void txcal_debuge_mode(void);
extern void txdc_cal_v70(uint32_t);
extern uint32_t get_power_atten(int32_t, uint32_t, uint32_t, uint32_t,
                                uint32_t);
extern uint32_t txiq_cover(uint32_t, int32_t, int8_t *);

/* Model the live a0 word at the work-mode call boundary. */
extern uint32_t txcal_work_mode(uint32_t);

typedef void (*phy_write_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_read_fn)(uint32_t, uint32_t);
typedef uint32_t (*phy_mode_fn)(uint32_t);
typedef void (*phy_cal_fn)(uint32_t);
typedef uint16_t phy_halfword __attribute__((__may_alias__));

static int8_t clamp_iq(int8_t value, int limit)
{
    if (value > limit)
        return (int8_t)limit;
    if (value < -limit)
        return (int8_t)-limit;
    return value;
}

uint32_t rfcal_txiq(uint32_t setting, uint32_t dc_arg, uint32_t out_addr,
                   uint32_t iq_arg, uint32_t atten_arg, uint32_t mode)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x7cu);
    volatile uint32_t *const saved_reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x40u);
    const uint8_t revision = ((const volatile uint8_t *)PHY_PARAM_BYTES)[162];
    const uint32_t range = (uint8_t)(revision - 16u) <= 1u ? 30u : 56u;
    _Alignas(4) int8_t iq[12];

    *control = *control | 0x00000800u;
    *control = *control & ~0x00001000u;
    txcal_debuge_mode();

    ((phy_write_fn)g_phyFuns->pbus_force_test)(1u, 2u, setting);

    if (mode == 1u) {
        struct phy_funcs *table = g_phyFuns;
        phy_write_fn write = (phy_write_fn)table->pbus_force_test;
        uint32_t value = ((phy_read_fn)table->pbus_rd)(1u, 1u);
        write(1u, 1u, (uint16_t)(value | 2u));
    }

    if (mode == 2u) {
        ((phy_mode_fn)g_phyFuns->loopback_mode_en)(1u);
        txdc_cal_v70(dc_arg);
    } else {
        ((phy_cal_fn)g_phyFuns->pbus_set_dco)(dc_arg);
    }

    const uint32_t param =
        *(const volatile phy_halfword *)(const void *)(PHY_PARAM_BYTES + 828);
    const int32_t signed_iq = (int16_t)iq_arg;
    const uint32_t saved = *saved_reg;
    const uint32_t attenuation =
        get_power_atten(signed_iq, atten_arg, range, param, 0u);
    const uint32_t cover_a0 = txiq_cover((uint8_t)attenuation, signed_iq, iq);
    uint32_t result = txcal_work_mode(cover_a0);

    const uint32_t i = (uint8_t)clamp_iq(iq[0], 15);
    const uint32_t q = (uint8_t)clamp_iq(iq[1], 31);
    *(volatile uint16_t *)(uintptr_t)out_addr =
        (uint16_t)(((i & 31u) << 6) | (q & 63u));

    *saved_reg = saved;
    if (mode == 2u)
        result = ((phy_mode_fn)g_phyFuns->loopback_mode_en)(0u);

    *control = *control | 0x00001000u;
    return result;
}
