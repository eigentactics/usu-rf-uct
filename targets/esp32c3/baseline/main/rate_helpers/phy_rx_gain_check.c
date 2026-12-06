/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void pbus_rx_dco_cal(uint32_t, uint8_t *, uint32_t, uint32_t,
                            uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
extern void stop_tx_tone(uint32_t);
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);


uint32_t phy_rx_gain_check(uint32_t print_enabled)
{
    static const uint16_t gain[2] = {0x01ee, 0x01d0};
    _Alignas(4) uint8_t dco[8] = {0, 1, 0, 1, 0, 1, 0, 1};
    int32_t measurement[3];
    int16_t sample[2];
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x88u);

    typedef uint32_t (*word_call)(uint32_t);
    typedef void (*one_arg_call)(uint32_t);
    typedef void (*three_arg_call)(uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*measure_call)(uint32_t, uint32_t, int32_t *);
    typedef int32_t (*score_call)(int32_t);
    typedef int32_t (*limit_call)(int32_t, int32_t, int32_t);

    ((one_arg_call)g_phyFuns->pbus_debugmode)(print_enabled);
    ((one_arg_call)g_phyFuns->pbus_xpd_rx_on)(0);
    ((one_arg_call)g_phyFuns->loopback_mode_en)(1);
    *reg = (*reg & UINT32_C(0xffff00ff)) | UINT32_C(0x0000d000);

    for (int i = 0; i < 2; ++i) {
        ((three_arg_call)g_phyFuns->pbus_force_test)(1, 1, 497);
        ((three_arg_call)g_phyFuns->pbus_force_test)(1, 1, 505);
        ((three_arg_call)g_phyFuns->set_loopback_gain)(0, gain[i], 0);
        pbus_rx_dco_cal(4000, dco, 10, 0, 0);
        start_tx_tone_step(1, 128, 64, 0, 0, 0);
        ets_delay_us(5);

        uint32_t result = ((measure_call)g_phyFuns->dc_iq_est)(1, 4096, measurement);
        ((one_arg_call)g_phyFuns->iq_est_disable)(result);

        if (i == 0 ||
            (((score_call)g_phyFuns->abs_temp)(measurement[0]) <= 49 &&
             ((score_call)g_phyFuns->abs_temp)(measurement[1]) <= 49)) {
            sample[i] = (int16_t)measurement[2];
        } else {
            /* The rejected sample retains its stack contents. */
            __asm__ volatile ("" : "=m"(sample[1]));
        }

        if (print_enabled != 0) {
            phy_printf("%d,%d,%d,%d, %d\n", i, (int)measurement[2],
                       (int)measurement[0], (int)measurement[1],
                       (int)sample[i]);
        }

        stop_tx_tone(1);
    }

    int32_t difference = 0;
    if (sample[0] > 20)
        difference = (int16_t)((int32_t)(uint16_t)sample[1] - sample[0]);

    phy_param.rx_delta = (uint8_t)((limit_call)g_phyFuns->get_data_sat)(difference, 20, -20);
    *reg = *reg & UINT32_C(0xffff00ff);
    ((one_arg_call)g_phyFuns->loopback_mode_en)(0);
    uint32_t result = ((word_call)g_phyFuns->pbus_xpd_rx_on)(0);
    return ((word_call)g_phyFuns->pbus_workmode)(result);
}
