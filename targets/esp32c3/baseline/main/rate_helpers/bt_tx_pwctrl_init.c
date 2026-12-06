/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void txcal_debuge_mode(void);
extern void tx_pwctrl_init_cal(uint32_t, uint8_t *, uint8_t *, uint8_t *);
extern uint32_t txcal_work_mode(void);

/*
 * A byte-array view of phy_param: with only the struct declaration, GCC's
 * -Os schedule of this body differs, so offsets come from the struct but the
 * accesses go through this alias of the same symbol.
 */
extern uint8_t phy_param_raw[sizeof(struct phy_param)] __asm__("phy_param");
#define PARAM_AT(field) (phy_param_raw + offsetof(struct phy_param, field))

typedef uint32_t phy_word_t __attribute__((__may_alias__));
typedef uint16_t phy_halfword_t __attribute__((__may_alias__));

typedef uint32_t (*read3_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*write4_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*write3_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*read2_fn)(uint32_t, uint32_t);
typedef uint32_t (*read1_fn)(uint32_t);
typedef void (*apply_fn)(uint8_t *);

static __attribute__((__used__, __noinline__))
uint32_t bt_tx_pwctrl_init_impl(uint32_t incoming_a0)
{
    volatile phy_word_t *const flags =
        (volatile phy_word_t *)PARAM_AT(param_flag);

    if ((*flags & UINT32_C(0x8000)) != 0)
        return incoming_a0;

    uint32_t gain = phy_param_raw[104u + phy_param_raw[164]];
    uint32_t saved[4];

    for (uint32_t i = 0; i < 4; ++i)
        saved[i] = ((read3_fn)PHY_FUN(g_phyFuns, i2c_read))(103, 1, 28 + i);

    for (uint32_t i = 0; i < 4; ++i)
        ((write4_fn)PHY_FUN(g_phyFuns, i2c_write))(103, 1, 28 + i, 2);

    txcal_debuge_mode();

    ((write3_fn)PHY_FUN(g_phyFuns, pbus_force_test))(5, 1, gain);
    ((write3_fn)PHY_FUN(g_phyFuns, pbus_force_test))(1, 2, 0);

    /* The read callback can change the dispatch table. */
    struct phy_funcs *table = g_phyFuns;
    write3_fn write = (write3_fn)PHY_FUN(table, pbus_force_test);
    uint32_t value = ((read2_fn)PHY_FUN(table, pbus_rd))(1, 1);
    write(1, 1, (uint16_t)(value | 2u));

    ((write3_fn)PHY_FUN(g_phyFuns, pbus_force_test))(4, 2, 0);

    uint32_t index = (uint8_t)((read1_fn)PHY_FUN(g_phyFuns, bt_bb_to_index))(0);
    ((apply_fn)PHY_FUN(g_phyFuns, pbus_set_dco))(PARAM_AT(bt_txdc) + 8u * index);

    if ((phy_param_raw[516] & 0xf0u) != 0x10u)
        tx_pwctrl_init_cal(1, PARAM_AT(bt_pwctrl_atten), PARAM_AT(bt_cal_power),
                          PARAM_AT(bt_cal_atten));

    write4_fn restore_first = (write4_fn)PHY_FUN(g_phyFuns, i2c_write);
    *(volatile phy_halfword_t *)(phy_param_raw + 382) = 0;
    restore_first(103, 1, 28, saved[0]);

    for (uint32_t i = 1; i < 4; ++i)
        ((write4_fn)PHY_FUN(g_phyFuns, i2c_write))(103, 1, 28 + i, saved[i]);

    uint32_t result = txcal_work_mode();
    *flags = *flags | UINT32_C(0x8000);
    return result;
}

/* The original early exit leaves the incoming a0 unchanged. */
__attribute__((__naked__))
uint32_t bt_tx_pwctrl_init(void)
{
    __asm__("tail bt_tx_pwctrl_init_impl");
}
