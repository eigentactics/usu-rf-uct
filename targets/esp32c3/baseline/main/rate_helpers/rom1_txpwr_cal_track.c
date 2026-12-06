/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern int32_t rom2_temp_to_power1(int32_t, int32_t, uint32_t);
extern uint32_t rom_phy_bbpll_cal(uint32_t);
extern void rom1_bt_set_tx_gain(uint32_t);
extern void ram1_wifi_set_tx_gain(uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

#define OFF(field) offsetof(struct phy_param, field)

typedef uint16_t phy_halfword __attribute__((__may_alias__));
typedef int32_t (*phy_unary_fn)(int32_t);
typedef int32_t (*phy_ternary_fn)(int32_t, int32_t, int32_t);

static inline uint16_t load_u16(unsigned offset)
{
    return *(const phy_halfword *)(PHY_PARAM_BYTES + offset);
}

static inline int32_t load_s16(unsigned offset)
{
    return (int16_t)load_u16(offset);
}

static inline int32_t load_s8(unsigned offset)
{
    return (int8_t)PHY_PARAM_BYTES[offset];
}

static inline void store_u16(unsigned offset, uint16_t value)
{
    *(phy_halfword *)(PHY_PARAM_BYTES + offset) = value;
}

uint32_t rom1_txpwr_cal_track(uint32_t mode, uint32_t apply, uint32_t debug)
{
    int32_t reference;
    if (mode == 0 && PHY_PARAM_BYTES[516] == 1)
        reference = load_s16(524);
    else if (mode == 1 && PHY_PARAM_BYTES[516] == 16)
        reference = load_s16(526);
    else
        reference = load_s16(528);

    int32_t delta = ((phy_unary_fn)g_phyFuns->abs_temp)(
        load_s16(OFF(temp_code)) - reference);
    int32_t threshold = delta > 7 ? 4 : 2;

    phy_ternary_fn convert = (phy_ternary_fn)g_phyFuns->get_data_sat;
    int32_t temperature = load_s16(OFF(temp_code));
    int32_t arg2 = load_s16(mode == 0 ? 174 : 178);
    int32_t arg1 = load_s16(mode == 0 ? 176 : 180);
    int32_t converted = (int16_t)convert(temperature, arg1, arg2);

    int32_t result = ((phy_unary_fn)g_phyFuns->abs_temp)(
        converted - load_s16(150));
    int32_t correction;
    if (result < threshold) {
        correction = load_s8(OFF(correct_power));
    } else {
        result = rom2_temp_to_power1(converted, reference, mode);
        correction = result;
    }

    unsigned last_offset = mode == 0 ? OFF(wifi_correct_power) : OFF(bt_correct_power);
    if (apply == 0 || load_s8(last_offset) == correction)
        return (uint32_t)result;

    rom_phy_bbpll_cal(1);
    uint16_t current = load_u16(OFF(temp_code));
    phy_param.correct_power = (uint8_t)correction;
    store_u16(150, current);

    if (mode == 0) {
        uint32_t gain = phy_param.channel;
        phy_param.wifi_correct_power = (uint8_t)correction;
        ram1_wifi_set_tx_gain(gain, 0);
    } else {
        phy_param.bt_correct_power = (uint8_t)correction;
        rom1_bt_set_tx_gain(0);
    }

    if (debug != 0) {
        int32_t logged_temperature = load_s16(OFF(temp_code));
        int32_t logged_correction = load_s8(OFF(correct_power));
        phy_printf("correct_power=%d,temp=%d %d\n",
                   (int)logged_correction, (int)logged_temperature,
                   (int)reference);
    }

    return rom_phy_bbpll_cal(0);
}
