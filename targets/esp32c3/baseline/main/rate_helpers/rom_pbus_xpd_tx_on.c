/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"


typedef void (*pbus_init_fn)(void *, uint32_t);
typedef uint32_t (*pbus_write_fn)(uint32_t, uint32_t, uint32_t);

uint32_t rom_pbus_xpd_tx_on(uint32_t arg0, uint32_t arg1)
{
    uint32_t config[2] = {0x01000100u, 0x01000100u};

    ((pbus_init_fn)g_phyFuns->pbus_set_dco)(config, arg1);

    ((pbus_write_fn)g_phyFuns->pbus_force_test)(0, 1, 1);
    ((pbus_write_fn)g_phyFuns->pbus_force_test)(1, 1, 124);
    ((pbus_write_fn)g_phyFuns->pbus_force_test)(1, 2, arg1);
    ((pbus_write_fn)g_phyFuns->pbus_force_test)(4, 1, 127);
    ((pbus_write_fn)g_phyFuns->pbus_force_test)(5, 1, arg0);
    return ((pbus_write_fn)g_phyFuns->pbus_force_test)(4, 2, 0);
}
