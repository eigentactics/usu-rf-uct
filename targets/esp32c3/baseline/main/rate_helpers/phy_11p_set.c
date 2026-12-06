/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

/* Byte view bound to the same symbol; the struct-typed view reschedules this body. */
extern uint8_t phy_param_raw[sizeof(struct phy_param)] __asm__("phy_param");
#define PARAM_BYTE(member) phy_param_raw[offsetof(struct phy_param, member)]

typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t phy_11p_set(uint32_t enable, uint32_t mode)
{
    static const uint8_t registers[] = {4, 5, 12, 13, 6, 7, 14, 15};
    volatile uint32_t *const wifi_bb_cfg =
        (volatile uint32_t *)(uintptr_t)SYSCON_WIFI_BB_CFG_REG;
    volatile uint32_t *const reg_1c030 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x30u);
    struct phy_funcs *table = g_phyFuns;

    PARAM_BYTE(p11_enable) = (uint8_t)enable;
    PARAM_BYTE(p11_mode) = (uint8_t)mode;
    phy_write_fn write = (phy_write_fn)table->i2c_write;

    uint32_t control = *wifi_bb_cfg & ~UINT32_C(0x1c);
    if (enable != 0)
        control |= mode != 0 ? UINT32_C(0x14) : UINT32_C(0x10);
    *wifi_bb_cfg = control;

    control = *reg_1c030;
    if (enable != 0)
        control &= ~UINT32_C(0x20);
    else
        control |= UINT32_C(0x20);
    *reg_1c030 = control;

    uint32_t scaled = 0;
    if (enable != 0) {
        scaled = ((PARAM_BYTE(rc_dout) + 56u) * 103u)
                 / (mode != 0 ? 50u : 100u) - 8u;
        if (scaled > 63u)
            scaled = 63u;
    }

    for (unsigned i = 0; i < 7; ++i) {
        uint32_t value = enable != 0 ? scaled : phy_param_raw[i < 4 ? offsetof(struct phy_param, rc_wifi[0])
                                                        : offsetof(struct phy_param, rc_wifi[1])];
        (void)write(103u, 1u, registers[i], value);
        write = (phy_write_fn)g_phyFuns->i2c_write;
    }

    return write(103u, 1u, registers[7],
                 enable != 0 ? scaled : PARAM_BYTE(rc_wifi[1]));
}
