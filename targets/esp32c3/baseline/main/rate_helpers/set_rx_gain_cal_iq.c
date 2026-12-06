/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void txiq_set_reg(int32_t value, uint32_t selector);
extern void pbus_rx_dco_cal(uint32_t, uint32_t *, uint32_t, uint32_t,
                           uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
extern void stop_tx_tone(uint32_t);
extern uint32_t get_rfcal_rxiq_data(uint32_t, uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

typedef void (*phy_void0_fn)(void);
typedef void (*phy_void1_fn)(uint32_t);
typedef void (*phy_void2_fn)(uint32_t, uint32_t);
typedef void (*phy_void3_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_word1_fn)(uint32_t);
typedef uint32_t (*phy_word2_fn)(uint32_t, uint32_t);
typedef uint32_t (*phy_word5_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t);
typedef void (*phy_void6_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t);

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t set_rx_gain_cal_iq(uint32_t save_restore, uint32_t tone,
                           uint32_t output_addr, uint32_t debug)
{
    static const uint8_t tx_gain[] = {63, 31, 15, 7, 3, 1, 0};
    static const uint8_t bb_gain[] = {0, 32};
    uint32_t saved = 0;

    if (save_restore != 0) {
        saved = ((phy_word5_fn)g_phyFuns->i2c_read_mask)(103, 1, 3, 2, 2);
        ((phy_void6_fn)g_phyFuns->i2c_write_mask)(103, 1, 3, 2, 2, 0);
    }

    ((phy_void1_fn)g_phyFuns->loopback_mode_en)(1);
    ((phy_void1_fn)g_phyFuns->set_rxclk_en)(1);
    ((phy_void1_fn)g_phyFuns->set_txclk_en)(1);

    REG32((DR_REG_FE_BASE + 0x7c)) |= 0x08000000u;
    REG32((DR_REG_FE_BASE + 0x7c)) &= 0xefffffffu;
    REG32((DR_REG_FE_BASE + 0x7c)) &= 0xffffefffu;

    uint32_t iq = (uint32_t)PHY_PARAM_BYTES[0x14c]
                | ((uint32_t)PHY_PARAM_BYTES[0x14d] << 8);
    int32_t iq1 = (int32_t)((iq >> 6) & 31u);
    int32_t iq0 = (int32_t)(iq & 63u);
    if (iq1 & 16)
        iq1 -= 32;
    if (iq0 & 32)
        iq0 -= 64;
    txiq_set_reg(iq1, 1);
    txiq_set_reg(iq0, 0);

    uint32_t dco = 0x01000100u;
    for (uint32_t i = 0; i < 2; ++i) {
        uint32_t bb = 128u + bb_gain[i];
        uint32_t gain_index = i + 2;
        int attenuation = 24;
        uint32_t last_tx_gain;

        for (unsigned attempt = 0; attempt < 4; ++attempt) {
            last_tx_gain = tx_gain[gain_index];
            ((phy_void3_fn)g_phyFuns->set_loopback_gain)(last_tx_gain, 260, bb);
            pbus_rx_dco_cal(4000, &dco, 10, 0, 0);
            ((phy_void3_fn)g_phyFuns->pbus_force_test)(1, 1, 497);
            ((phy_void3_fn)g_phyFuns->pbus_force_test)(1, 1, 505);
            start_tx_tone_step(1, tone, (uint8_t)attenuation, 0, 0, 0);
            ((phy_void2_fn)g_phyFuns->iq_est_enable)(1, 1023);

            int32_t power = (int32_t)REG32((DR_REG_FE_BASE + 0x164)) >> 7;
            if (debug != 0) {
                uint32_t rftx = ((phy_word2_fn)g_phyFuns->pbus_rd)(5, 1);
                uint32_t bb_read = ((phy_word2_fn)g_phyFuns->pbus_rd)(1, 2);
                int dc_i = (int32_t)REG32((DR_REG_FE_BASE + 0x15c)) >> 16;
                int dc_q = (int32_t)REG32((DR_REG_FE_BASE + 0x160)) >> 16;
                phy_printf("total_pwr=%ld, min=%ld, max=%ld, rftx=0x%x, "
                           "bb=0x%x, att=%d, dc_i=%d, dc_q=%d\n",
                           (long)power, 16384L, 131072L, (unsigned)rftx,
                           (unsigned)bb_read, attenuation, dc_i, dc_q);
            }

            ((phy_void0_fn)g_phyFuns->iq_est_disable)();
            stop_tx_tone(1);

            if (power > 131072) {
                if (gain_index < 6)
                    ++gain_index;
                else
                    attenuation += 20;
            } else if (power < 16384) {
                if (gain_index > 0)
                    --gain_index;
                else
                    attenuation -= 20;
            } else {
                break;
            }

            if (attenuation > 120)
                attenuation = 120;
            if (attenuation < 0)
                attenuation = 0;
        }

        if (debug != 0) {
            phy_printf("rxiq: rftx=0x%x, rfrx=x%x, att=%d, bb=0x%x, %d, %d\n",
                       (unsigned)last_tx_gain, 260u, attenuation,
                       (unsigned)bb, (int)i, 2);
        }

        uint32_t result = get_rfcal_rxiq_data(tone, (uint8_t)attenuation,
                                              debug);
        *(uint16_t *)(uintptr_t)(output_addr + 2u * i) = (uint16_t)result;
    }

    if (save_restore != 0)
        ((phy_void6_fn)g_phyFuns->i2c_write_mask)(103, 1, 3, 2, 2, saved);

    uint32_t result = ((phy_word1_fn)g_phyFuns->loopback_mode_en)(0);
    REG32((DR_REG_FE_BASE + 0x7c)) |= 0x10000000u;
    REG32((DR_REG_FE_BASE + 0x7c)) |= 0x00001000u;
    return result;
}
