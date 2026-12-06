/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern uint32_t force_txrx_off(uint32_t);
extern void set_rx_gain_table(uint32_t, uint32_t);
extern void chip_v7_set_chan(int32_t, int32_t);

typedef uint32_t phy_word_t __attribute__((__may_alias__));

uint32_t rx_table_track(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)SYSCON_WIFI_BB_CFG_REG;
    const volatile signed char *const params =
        (const volatile signed char *)PHY_PARAM_BYTES;
    volatile phy_word_t *const gain_flags =
        (volatile phy_word_t *)(void *)&phy_param.param_flag;

    (void)force_txrx_off(1);

    uint32_t reg_value = *reg;
    int32_t chan = params[498];
    int32_t chan_arg = params[500];
    *reg = reg_value & ~UINT32_C(0x2);

    *gain_flags = *gain_flags & ~UINT32_C(0x380);
    set_rx_gain_table(0x985, 0);

    ((void (*)(void))g_phyFuns->mac_enable_bb)();
    chip_v7_set_chan(chan, chan_arg);
    return force_txrx_off(0);
}
