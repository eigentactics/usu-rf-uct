/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_phyFuns;
extern void phy_set_freq(uint32_t, uint32_t);
extern uint32_t force_rx_gain(uint32_t, uint32_t, uint32_t);
extern void dig_gpio_out(uint32_t, uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern int phy_corr_pwr_sum(uint32_t);
extern int phy_printf(const char *, ...);

/* Keep the external memset call even though the samples are overwritten. */
extern void *test_div_adc_memset(void *, int, size_t) __asm__("memset");

typedef void (*phy_call0_t)(void);
typedef void (*phy_call3_t)(uint32_t, uint32_t, uint32_t);
typedef void (*phy_call6_t)(uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t);

uint32_t test_div_adc(uint32_t enabled, uint32_t setting)
{
    int samples[10];

    test_div_adc_memset(samples, 0, sizeof samples);
    phy_set_freq(2485, 0);
    force_rx_gain(1, 55, 0);

    for (int pass = 0; pass < 2; ++pass) {
        ((phy_call6_t)g_phyFuns[111])(102, 0, 4, 3, 2, pass + 2);

        if (enabled != 0) {
            ((phy_call0_t)g_phyFuns[117])();
            ((phy_call3_t)g_phyFuns[115])(1, 1, setting);
            ets_delay_us(100);
            ((phy_call3_t)g_phyFuns[115])(1, 1, 393);
        }

        dig_gpio_out(2, (uint8_t)pass, 3);
        ets_delay_us(100);

        for (int i = 0; i < 10; ++i) {
            samples[i] = phy_corr_pwr_sum(128);
            ets_delay_us(3000);
        }

        for (int i = 0; i < 10; ++i)
            phy_printf("%d,%d,%d\n", pass, i, samples[i]);
    }

    ((phy_call0_t)g_phyFuns[118])();
    return force_rx_gain(0, 55, 0);
}
