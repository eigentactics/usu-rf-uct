/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"
extern void txdc_cal_v70(uint8_t *);

typedef uint32_t phy_word __attribute__((__may_alias__));
typedef uint32_t (*phy_fn1)(uint32_t);
typedef uint32_t (*phy_fn2)(uint32_t, uint32_t);
typedef void (*phy_fn3)(uint32_t, uint32_t, uint32_t);

uint32_t bt_txdc_cal(void)
{
    const uint32_t mode =
        (uint8_t)(phy_param.cal_mode - 16) <= 1u ? 3u : 15u;
    phy_word *const flags = (phy_word *)(void *)&phy_param.param_flag;

    if ((*flags & UINT32_C(0x1000)) != 0)
        return mode;

    ((phy_fn1)g_phyFuns->pbus_debugmode)(mode);
    ((phy_fn2)g_phyFuns->pbus_xpd_tx_on)(mode, 32u);

    struct phy_funcs *table = g_phyFuns;
    phy_fn3 write_reg = (phy_fn3)table->pbus_force_test;
    uint32_t value = ((phy_fn2)table->pbus_rd)(1u, 1u);
    write_reg(1u, 1u, (uint16_t)(value | 2u));

    for (uint32_t i = 0; i < 3u; ++i) {
        value = ((phy_fn1)g_phyFuns->bt_index_to_bb)(i);
        ((phy_fn3)g_phyFuns->pbus_force_test)(1u, 2u, value);
        txdc_cal_v70((uint8_t *)&phy_param.bt_txdc[4u * i]);
    }

    /* The final indirect call inherits a0 from the preceding call. */
    value = ((phy_fn1)g_phyFuns->pbus_xpd_rx_on)(0u);
    uint32_t result = ((phy_fn1)g_phyFuns->pbus_workmode)(value);
    *flags |= UINT32_C(0x1000);
    return result;
}
