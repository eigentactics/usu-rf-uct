/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rx_cal_flag[3];
extern uint8_t dreg_1p1_data[3];
extern uint8_t xtal_dphase_data[3];
extern uint8_t freq_rx_cal_en;
extern void **g_phyFuns;

extern uint32_t ble_chan_trans_to_normal(uint32_t);
extern void phy_set_freq(uint32_t, uint32_t);
extern uint32_t phy_corr_pwr_sum(uint32_t);
extern int phy_printf(const char *, ...);

/* The original passes through the RV32 a0 word from these calls. */
extern uint32_t ets_delay_us(uint32_t);
extern uint32_t rom_phy_bbpll_cal(uint32_t);
extern uint32_t force_rx_gain(uint32_t, uint32_t, uint32_t);

typedef uint32_t (*phy_field_read_fn)(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t);
typedef void (*phy_field_write_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);

static void write_dreg(uint32_t value)
{
    ((phy_field_write_fn)g_phyFuns[111])(106, 0, 0, 7, 4, value);
}

static void write_dphase(uint32_t value)
{
    ((phy_field_write_fn)g_phyFuns[111])(97, 0, 8, 3, 3, value);
}

uint32_t ble_xtal_freq_cal(uint32_t enable, uint32_t channel, uint32_t log)
{
    volatile uint8_t *const flag = rx_cal_flag;
    volatile uint8_t *const dreg = dreg_1p1_data;
    volatile uint8_t *const dphase = xtal_dphase_data;

    uint32_t result = ble_chan_trans_to_normal(channel) << 1;
    uint16_t freq = (uint16_t)(0x962u + result);
    unsigned slot = freq == 0x988u ? 1u : freq == 0x9b0u ? 2u : 0u;

    if (flag[0] == 0) {
        result = ((phy_field_read_fn)g_phyFuns[110])(106, 0, 0, 7, 4);
        dreg[0] = (uint8_t)result;
        result = ((phy_field_read_fn)g_phyFuns[110])(97, 0, 8, 3, 3);
        dphase[0] = (uint8_t)result;
        flag[0] = 1;
    }

    if (*(volatile uint8_t *)&freq_rx_cal_en == 0 || slot == 0)
        return result;

    if (enable == 0) {
        write_dreg(dreg[0]);
        write_dphase(dphase[0]);
        ets_delay_us(100);
        return rom_phy_bbpll_cal(0);
    }

    rom_phy_bbpll_cal(1);
    if (!((flag[1] == 0 && freq == 0x988u) ||
          (flag[2] == 0 && freq == 0x9b0u))) {
        write_dreg(dreg[slot]);
        write_dphase(dphase[slot]);
        return ets_delay_us(10);
    }

    phy_set_freq((uint16_t)(freq + 5u), 0);
    force_rx_gain(1, 65, 0);

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60006110u;
    uint32_t best_power = UINT32_MAX;
    uint32_t best_phase = 0;
    uint32_t best_dreg = 15;

    for (uint32_t phase = 0; phase < 2; ++phase) {
        write_dphase(phase);
        for (uint32_t trim = 8; trim < 16; trim += 2) {
            write_dreg(trim);
            ets_delay_us(20);
            *reg = (*reg & ~0x300u) | 0x200u;
            ets_delay_us(20);
            *reg = *reg & ~0x300u;
            ets_delay_us(20);

            uint32_t power = phy_corr_pwr_sum(128);
            if (power < best_power) {
                best_power = power;
                best_phase = phase;
                best_dreg = trim;
            }

            if (log != 0)
                phy_printf("%d,%d,%d,%d,%d,%d\n", (int)phase, 3, (int)trim, (int32_t)power,
                           (int32_t)best_power, (int)best_dreg);
        }
    }

    write_dreg(best_dreg);
    write_dphase(best_phase);
    result = force_rx_gain(0, 65, 0);
    dreg[slot] = (uint8_t)best_dreg;
    flag[slot] = 1;
    dphase[slot] = (uint8_t)best_phase;
    return result;
}
