/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void chip_v7_set_chan_ana(int32_t);
extern void rx_chan_dc_sort(uint32_t, uint8_t *);
extern void pbus_rx_dco_cal_1step_new(uint32_t, uint32_t, uint32_t,
                                    int16_t *, void *, uint8_t *);

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint32_t word_t __attribute__((__may_alias__));

typedef uint32_t (*switch_fn)(uint32_t);
typedef uint32_t (*read_field_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
typedef void (*write_field_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
typedef void (*set_gain_fn)(uint32_t);
typedef void (*write_pbus_fn)(uint32_t, uint32_t, uint32_t);

static inline uint8_t load_byte(uint32_t addr)
{
    return *(const uint8_t *)(uintptr_t)addr;
}

static inline uint16_t load_halfword(uint32_t addr)
{
    return *(const halfword_t *)(uintptr_t)addr;
}

static inline uint32_t load_word(uint32_t addr)
{
    return *(const word_t *)(uintptr_t)addr;
}

static inline void store_word(uint32_t addr, uint32_t value)
{
    *(word_t *)(uintptr_t)addr = value;
}

static inline void write_cal_field(uint32_t value)
{
    ((write_field_fn)PHY_FUN(g_phyFuns, i2c_write_mask))(103, 1, 3, 2, 2, value);
}

static inline void write_pbus(uint32_t reg, uint32_t bank, uint32_t value)
{
    ((write_pbus_fn)PHY_FUN(g_phyFuns, pbus_force_test))(reg, bank, value);
}

uint32_t set_rx_gain_cal_dc(uint32_t flag, uint32_t mode,
                            uint32_t stop_mode, uint32_t gains,
                            uint32_t dc0, uint32_t dc1,
                            uint32_t channel_dc, uint32_t gain_count)
{
    struct {
        _Alignas(uint32_t) int16_t dc[2];
        uint16_t gain_bits[6];
        uint32_t work[3];
        uint8_t sort_keys[56];
    } local;
    uint32_t saved_field = 0;
    uint32_t first_dc0 = 9;

    local.gain_bits[0] = 0;
    local.gain_bits[1] = 1;
    local.gain_bits[2] = 5;
    local.gain_bits[3] = 13;
    local.gain_bits[4] = 29;
    local.gain_bits[5] = 31;

    ((switch_fn)PHY_FUN(g_phyFuns, set_rxclk_en))(1);
    ((switch_fn)PHY_FUN(g_phyFuns, set_txclk_en))(1);
    chip_v7_set_chan_ana(14);
    phy_param.channel = 14;

    if (flag != 0) {
        saved_field = ((read_field_fn)PHY_FUN(g_phyFuns, i2c_read_mask))(103, 1, 3, 2, 2);
        write_cal_field(0);
        first_dc0 = 0;
    }

    while (mode < stop_mode) {
        uint32_t slots = 3;
        uint32_t channels = mode == 2 ? 7 : 1;
        uint32_t dc0_index = first_dc0;
        uint32_t dc1_index = 0;

        if (mode == 0 || mode == 1) {
            slots = mode == 0 ? gain_count : 4;
            local.dc[0] = 256;
            local.dc[1] = 256;
        }

        for (uint32_t channel = 1; channel <= channels; ++channel) {
            uint32_t key_base = 2u * slots * (channel - 1u);
            uint32_t dc_base = channel_dc + 4u * key_base;

            if (mode == 2) {
                chip_v7_set_chan_ana((int8_t)(2u * channel));
                if (flag != 0)
                    write_cal_field(0);
            }

            for (uint32_t j = 0; (uint8_t)j < slots; ++j) {
                uint32_t gain;
                uint8_t *key = local.sort_keys + key_base + j;

                if (mode == 0) {
                    gain = (uint32_t)load_byte(gains + j) << 8;
                } else if (mode == 1) {
                    gain = (uint16_t)(((uint32_t)local.gain_bits[j] << 3) |
                                      ((uint32_t)load_byte(gains + 2u) << 8));
                } else {
                    gain = (uint32_t)load_byte(gains + gain_count + j - 3u)
                           << 8;
                }
                ((set_gain_fn)PHY_FUN(g_phyFuns, pbus_set_rxgain))(gain);

                if (mode == 1) {
                    write_pbus(2, 1, load_halfword(dc0 + 46u));
                    write_pbus(3, 1, load_halfword(dc0 + 44u));
                } else if (mode == 2) {
                    write_pbus(2, 2, load_halfword(dc1 + 6u));
                    write_pbus(3, 2, load_halfword(dc1 + 4u));

                    uint32_t seed = load_word(dc0 + 44u);
                    local.dc[0] = (int16_t)(seed >> 16);
                    local.dc[1] = (int16_t)seed;
                } else {
                    write_pbus(2, 2, 256);
                    write_pbus(3, 2, 256);
                }

                pbus_rx_dco_cal_1step_new(flag, mode, 0x800, local.dc,
                                         local.work, key);

                uint32_t packed = ((uint32_t)local.dc[0] << 16) |
                                  (uint32_t)(int32_t)local.dc[1];

                if (mode == 1) {
                    store_word(dc1 + 4u * dc1_index, packed);
                    dc1_index = (uint8_t)(dc1_index + 1u);
                } else if (mode == 0) {
                    store_word(dc0 + 4u * dc0_index, packed);
                    dc0_index = (uint8_t)(dc0_index + 1u);
                } else {
                    store_word(dc_base + 4u * j, packed);
                    store_word(dc_base + 4u * (slots + j), packed);
                    key[slots] = *key;
                }
            }
        }

        mode = (uint8_t)(mode + 1u);
    }

    if (flag != 0)
        write_cal_field(saved_field);
    else
        rx_chan_dc_sort(channel_dc, local.sort_keys);

    ((switch_fn)PHY_FUN(g_phyFuns, set_rxclk_en))(0);
    return ((switch_fn)PHY_FUN(g_phyFuns, set_txclk_en))(0);
}
