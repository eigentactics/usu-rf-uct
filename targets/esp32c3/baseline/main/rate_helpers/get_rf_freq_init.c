/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void rom2_write_pll_cap(uint32_t cap);
extern uint32_t rom2_read_pll_cap(void);
extern void set_rfpll_freq(uint32_t ref, uint32_t freq, uint32_t mode,
                           uint8_t *data);
extern void rfpll_set_freq(uint32_t freq, uint32_t ref, uint32_t mode,
                           uint8_t *data);
extern uint32_t wr_rf_freq_mem(uint32_t index, uint32_t *words);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*read_field_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
typedef void (*write_field_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
typedef uint32_t (*cap_adjust_fn)(int32_t, uint32_t, uint32_t);

static uint32_t get_rf_freq_init_impl(uint32_t incoming_a0)
    __asm__("get_rf_freq_init_impl");

__attribute__((__used__, __noinline__))
static uint32_t get_rf_freq_init_impl(uint32_t incoming_a0)
{
    volatile alias_u32 *const flags =
        (volatile alias_u32 *)&phy_param.param_flag;

    if ((*flags & 32u) != 0)
        return incoming_a0;

    _Alignas(4) uint8_t pll_data[8];
    uint32_t words[3];

    rom2_write_pll_cap(200);
    ((write_field_fn)g_phyFuns->i2c_write_mask)(98, 1, 2, 7, 7, 0);
    set_rfpll_freq(phy_param.init_data_param[1], 2437, 0, pll_data);

    uint32_t field = ((read_field_fn)g_phyFuns->i2c_read_mask)(98, 1, 6, 3, 0);
    ((write_field_fn)g_phyFuns->i2c_write_mask)(98, 1, 2, 3, 0, field);
    ((write_field_fn)g_phyFuns->i2c_write_mask)(98, 1, 2, 7, 7, 1);

    set_rfpll_freq(phy_param.init_data_param[1], 2400, 0, pll_data);
    int32_t base = (int16_t)rom2_read_pll_cap();
    set_rfpll_freq(phy_param.init_data_param[1], 2464, 0, pll_data);
    int32_t delta = (int32_t)(int16_t)rom2_read_pll_cap() - base;

    int32_t numerator = 0;
    uint32_t result;
    for (uint32_t i = 0; i < 85; ++i) {
        rfpll_set_freq(2400u + i, phy_param.init_data_param[1], 0, pll_data);

        int32_t estimate = (int16_t)(base + numerator / 64);
        numerator += delta;
        uint32_t cap = ((cap_adjust_fn)g_phyFuns->get_data_sat)(estimate, 511, 0);

        uint32_t high = (((cap >> 8) & 0xffu) << 4) | field | 0x80u;
        words[0] = ((high & 0xffu) << 8) | (cap & 0xffu);
        words[1] = ((uint32_t)pll_data[0] << 16)
                 | ((uint32_t)pll_data[1] << 8)
                 | (uint32_t)pll_data[2];
        words[2] = 0;
        result = wr_rf_freq_mem(i, words);
    }

    uint32_t saved_flags = *flags;
    *(volatile alias_u16 *)(PHY_PARAM_BYTES + 226) = 0;
    *flags = saved_flags | 32u;
    return result;
}

/* The already-initialized path leaves the incoming a0 unchanged. */
__attribute__((__naked__))
uint32_t get_rf_freq_init(void)
{
    __asm__("tail get_rf_freq_init_impl");
}
