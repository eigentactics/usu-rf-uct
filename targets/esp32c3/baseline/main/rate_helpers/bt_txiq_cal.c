/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void rfcal_txiq(uint32_t, void *, void *, uint32_t, int32_t,
                       uint32_t);

typedef uint32_t phy_word_t __attribute__((__may_alias__));
typedef uint32_t (*reg_read_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*reg_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

static uint32_t bt_txiq_cal_impl(uint32_t entry_a0)
    __asm__("bt_txiq_cal_impl") __attribute__((__used__, __noinline__));

static uint32_t bt_txiq_cal_impl(uint32_t entry_a0)
{
    phy_word_t *const flags = (phy_word_t *)(void *)&phy_param.param_flag;
    const uint32_t calibrated = UINT32_C(0x800);

    if ((*flags & calibrated) != 0)
        return entry_a0;

    const uint32_t saved28 = ((reg_read_fn)g_phyFuns->i2c_read)(103, 1, 28);
    const uint32_t saved29 = ((reg_read_fn)g_phyFuns->i2c_read)(103, 1, 29);

    ((reg_write_fn)g_phyFuns->i2c_write)(103, 1, 28, 0);
    ((reg_write_fn)g_phyFuns->i2c_write)(103, 1, 29, 0);

    int32_t power = (uint8_t)(PHY_PARAM_BYTES[216] + 20);
    if (power >= 128)
        power -= 256;

    rfcal_txiq(0, phy_param.bt_txdc, &phy_param.bt_txiq, 32, power, 1);

    const uint32_t updated_flags = *flags | calibrated;
    struct phy_funcs *const restore_table = g_phyFuns;
    *flags = updated_flags;

    ((reg_write_fn)restore_table->i2c_write)(103, 1, 28, saved28);
    return ((reg_write_fn)g_phyFuns->i2c_write)(103, 1, 29, saved29);
}

/* The already-calibrated path leaves the incoming a0 unchanged. */
__attribute__((__naked__))
uint32_t bt_txiq_cal(void)
{
    __asm__("tail bt_txiq_cal_impl");
}
