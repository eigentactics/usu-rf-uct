/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

extern int phy_printf(const char *, ...);
extern void pbus_rx_dco_cal(uint32_t, uint32_t *, uint32_t,
                           uint32_t, uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t stop_tx_tone(uint32_t);

/* ILP32 soft-float passes binary32 arguments and results in integer registers. */
extern uint32_t delay_cal_phase_bits(uint32_t, uint32_t, uint32_t)
    __asm__("phy_delay_cal_phase");
extern int32_t f32_lt(uint32_t, uint32_t) __asm__("__ltsf2");
extern uint32_t f32_add(uint32_t, uint32_t) __asm__("__addsf3");
extern uint32_t f32_sub(uint32_t, uint32_t) __asm__("__subsf3");
extern uint32_t f32_div(uint32_t, uint32_t) __asm__("__divsf3");
extern uint32_t f32_mul(uint32_t, uint32_t) __asm__("__mulsf3");
extern int32_t f32_to_i32(uint32_t) __asm__("__fixsfsi");

typedef void (*phy_fn0)(void);
typedef void (*phy_fn1)(uint32_t);
typedef void (*phy_fn3)(uint32_t, uint32_t, uint32_t);
typedef void (*phy_measure_fn)(uint32_t, uint32_t, int32_t *);


uint32_t phy_ftm_delay_cal(uint32_t result_addr, uint32_t debug)
{
    volatile uint32_t *const reg78 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x78u);
    volatile uint32_t *const reg7c =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x7cu);
    int32_t *out = (int32_t *)(uintptr_t)result_addr;
    uint32_t dco[2] = {0x01000100u, 0x01000100u};
    int32_t sample[3];
    uint32_t bb = 0;
    uint32_t atten = 24;
    uint32_t saved_bit;
    uint32_t ret;

    /* csrs mstatus, rs1 */
    __asm__ volatile(".insn i 0x73, 2, x0, %0, 0x300"
                     : : "r"(0x2000u) : "memory");

    ((phy_fn0)g_phyFuns->pbus_debugmode)();
    ((phy_fn1)g_phyFuns->pbus_xpd_rx_on)(0);
    ((phy_fn3)g_phyFuns->pbus_force_test)(0, 1, 260);
    ((phy_fn3)g_phyFuns->pbus_force_test)(1, 1, 457);
    ((phy_fn1)g_phyFuns->set_txclk_en)(1);
    ((phy_fn1)g_phyFuns->set_rxclk_en)(1);

    saved_bit = *reg78 & 0x02000000u;
    *reg7c = *reg7c & 0xf7fff7ffu;
    *reg78 = *reg78 & 0xfdffffffu;

    for (unsigned pass = 0; pass < 2; ++pass) {
        ((phy_fn3)g_phyFuns->pbus_force_test)(1, 2, bb);
        pbus_rx_dco_cal(2048, dco, 10, 0, 0);
        start_tx_tone_step(1, 80, atten, 0, 0, 0);
        ((phy_measure_fn)g_phyFuns->dc_iq_est)(1, 2048, sample);

        if (sample[2] > 48) {
            if (pass == 0)
                bb = 0;
            else
                atten = 48;
        } else if (sample[2] > 41) {
            break;
        } else {
            if (pass == 0)
                atten = 12;
            else
                bb = 48;
        }
    }

    if (debug)
        phy_printf("dc=%d,%d, pwr=%d, bb=0x%x, atten=%d\n",
                   (int)sample[0], (int)sample[1], (int)sample[2],
                   (unsigned)bb, (int)atten);

    for (bb = 0; bb < 64; bb += 32) {
        uint32_t phase80, phase64, delta;
        int32_t cycle;

        ((phy_fn3)g_phyFuns->pbus_force_test)(4, 2, bb);
        pbus_rx_dco_cal(4000, dco, 10, 0, 0);
        phase80 = delay_cal_phase_bits(80, atten, debug);
        phase64 = delay_cal_phase_bits(64, atten, debug);
        if (f32_lt(phase80, phase64) < 0)
            phase80 = f32_add(phase80, 0x40c90ff9u);

        delta = f32_sub(phase80, phase64);
        delta = f32_div(delta, 0x407b53f7u);
        delta = f32_mul(delta, 0x44200000u);
        delta = f32_mul(delta, 0x42c80000u);
        cycle = f32_to_i32(delta);

        *out = cycle;
        if (debug)
            phy_printf("cycle=%d\n", (int)cycle);
        ++out;
    }

    *reg7c = *reg7c | 0x08000800u;
    *reg78 = (*reg78 & 0xfdffffffu) | saved_bit;

    ((phy_fn1)g_phyFuns->set_txclk_en)(0);
    ((phy_fn1)g_phyFuns->set_rxclk_en)(0);
    ((phy_fn1)g_phyFuns->pbus_xpd_rx_on)(0);
    ((phy_fn0)g_phyFuns->pbus_workmode)();
    ret = stop_tx_tone(1);

    /* csrc mstatus, rs1 */
    __asm__ volatile(".insn i 0x73, 3, x0, %0, 0x300"
                     : : "r"(0x6000u) : "memory");

    return ret;
}
