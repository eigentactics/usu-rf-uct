/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern int32_t get_bias_ref_code(void);

typedef void (*phy_noarg_fn)(void);
typedef void (*phy_config_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*phy_write_mask_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_read_fn)(uint32_t);

uint32_t phy_get_vdd33(void)
{
    int32_t bias = get_bias_ref_code();

    ((phy_noarg_fn)g_phyFuns->pbus_debugmode)();
    ((phy_config_fn)g_phyFuns->pbus_force_test)(4, 1, 2);
    ((phy_write_mask_fn)g_phyFuns->i2c_write_mask)(107, 0, 9, 7, 7, 1);

    uint32_t result = ((phy_read_fn)g_phyFuns->get_sar2_vol)(3);
    if (bias != 0) {
        /* RV32 MUL keeps the low 32 bits; DIV interprets them as signed. */
        int32_t product = (int32_t)(result * UINT32_C(3840));
        if (product == INT32_MIN && bias == -1) {
            /* RV32 DIV returns INT32_MIN on overflow; its low 16 bits are zero. */
            result = 0;
        } else {
            result = (uint16_t)(product / bias);
        }
    }

    ((phy_write_mask_fn)g_phyFuns->i2c_write_mask)(107, 0, 9, 7, 7, 0);
    ((phy_config_fn)g_phyFuns->pbus_force_test)(4, 1, 0);
    ((phy_noarg_fn)g_phyFuns->pbus_workmode)();

    return result;
}
