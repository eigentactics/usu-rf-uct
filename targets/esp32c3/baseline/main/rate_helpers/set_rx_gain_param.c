/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"
#include "phy/regs.h"


extern void set_rx_gain_cal_iq(uint32_t, uint32_t, uint16_t *, uint32_t);
extern void set_rx_gain_cal_dc(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t *, uint32_t *, uint32_t *, uint32_t);

typedef uint32_t phy_word __attribute__((may_alias));

typedef void (*phy_entry_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_unary_fn)(uint32_t);
typedef uint32_t (*phy_read_fn)(uint32_t, uint32_t);
typedef void (*phy_write_fn)(uint32_t, uint32_t, uint32_t);


static inline void set_rx_gain_analog_bit(void)
{
    struct phy_funcs *table = g_phyFuns;
    phy_write_fn write = (phy_write_fn)table->pbus_force_test;
    phy_read_fn read = (phy_read_fn)table->pbus_rd;
    uint32_t value = read(1, 1);

    write(1, 1, (uint16_t)(value | UINT32_C(2)));
}

uint32_t set_rx_gain_param(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                           uint32_t arg3, uint32_t arg4, uint32_t arg5)
{
    volatile uint32_t *const reg110 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + UINT32_C(0x110));
    volatile uint32_t *const reg07c =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + UINT32_C(0x7c));

    (void)arg3;
    (void)arg4;

    *reg110 |= UINT32_C(0x4000);
    *reg110 |= UINT32_C(0x8000);

    ((phy_entry_fn)g_phyFuns->pbus_debugmode)(arg0, arg1, arg2);
    ((phy_unary_fn)g_phyFuns->pbus_xpd_rx_on)(0);

    if (arg0 != 0) {
        set_rx_gain_analog_bit();
    } else {
        phy_word *const flags = (phy_word *)&phy_param.param_flag;

        if ((*flags & UINT32_C(0x400)) == 0) {
            set_rx_gain_cal_iq(0, 128, phy_param.rxiq, 0);
            *flags |= UINT32_C(0x400);
        }
    }

    *reg07c &= UINT32_C(0xf7ffffff);
    ((phy_unary_fn)g_phyFuns->pbus_xpd_rx_on)(0);

    if (arg0 != 0) {
        set_rx_gain_analog_bit();
        ((phy_write_fn)g_phyFuns->pbus_force_test)(4, 2, 24);
    }

    set_rx_gain_cal_dc(arg0 != 0, 0, arg0 != 0 ? 1 : 3, arg2,
                       phy_param.rxdc_rfrx_bt, phy_param.rxdc_rxbb_wifi,
                       phy_param.rxdc_chan_wifi, arg5);

    *reg110 &= UINT32_C(0xffff7fff);

    if (arg0 != 0)
        ((phy_write_fn)g_phyFuns->pbus_force_test)(4, 2, 0);

    uint32_t result = ((phy_unary_fn)g_phyFuns->pbus_xpd_rx_on)(0);
    return ((phy_unary_fn)g_phyFuns->pbus_workmode)(result);
}
