/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern float phy_get_sig_phase(long, long);
extern int phy_printf(const char *, ...);
extern float __mulsf3(float, float);
extern int __fixsfsi(float);

uint32_t phy_delay_cal_phase(uint32_t tone_arg0, uint32_t tone_arg1,
                            uint32_t print_phase)
{
    typedef uint32_t (*capture_start_fn)(uint32_t, uint32_t);
    typedef void (*capture_finish_fn)(uint32_t);

    start_tx_tone_step(1u, tone_arg0, tone_arg1, 0u, 0u, 0u);
    ets_delay_us(2u);

    capture_start_fn capture_start = (capture_start_fn)g_phyFuns->iq_est_enable;
    uint32_t capture_a0 = capture_start(1u, 0x3fffu);

    uint32_t r148 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x148u);
    uint32_t r154 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x154u);
    uint32_t r150 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x150u);
    uint32_t r14c = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x14cu);
    long sig_i = (long)(int32_t)(r148 + r154);
    long sig_q = (long)(int32_t)(r150 - r14c);

    /* The second dispatch inherits a0 from the first dispatch. */
    capture_finish_fn capture_finish = (capture_finish_fn)g_phyFuns->iq_est_disable;
    capture_finish(capture_a0);

    union {
        float value;
        uint32_t bits;
    } phase;
    phase.value = phy_get_sig_phase(sig_i, sig_q);

    if (print_phase != 0u) {
        int scaled = __fixsfsi(__mulsf3(phase.value, 10000.0f));
        phy_printf("sig_i=%ld, sig_q=%ld, phase:%d\n", sig_i, sig_q, scaled);
    }

    return phase.bits;
}
