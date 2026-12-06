/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

extern int32_t __fixsfsi(float);
extern void start_tx_tone(int32_t, int32_t, int32_t, int32_t, int32_t, int32_t);
extern void ets_delay_us(uint32_t);
extern void ram_get_corr_power(uint32_t *, int32_t);
extern void stop_tx_tone(int32_t);
extern int phy_printf(const char *, ...);

typedef void (*corr_start_fn)(int32_t, int32_t);
typedef int32_t (*power_convert_fn)(uint32_t, int32_t);
typedef void (*corr_finish_fn)(int32_t);

static uint32_t rx_tone_pwr_impl(float tone)
    __asm__("get_rx_tone_pwr_impl") __attribute__((used, noinline));

static uint32_t rx_tone_pwr_impl(float tone)
{
    uint32_t corr[4];
    int32_t frequency = __fixsfsi(tone);

    start_tx_tone(1, frequency, 0, 0, 0, 0);
    ets_delay_us(5);

    ((corr_start_fn)g_phyFuns[260 / 4])(1, 512);
    ram_get_corr_power(corr, 9);

    int32_t first = ((power_convert_fn)g_phyFuns[280 / 4])(corr[0], 0);
    int32_t second = ((power_convert_fn)g_phyFuns[280 / 4])(corr[1], 0);

    /* The original leaves the second conversion result in a0 for this call. */
    ((corr_finish_fn)g_phyFuns[264 / 4])(second);
    stop_tx_tone(1);

    return (uint32_t)phy_printf("%d,%d\n", first, second);
}

__attribute__((naked))
uint32_t get_rx_tone_pwr(void)
{
    /* Forward the incoming a0 unchanged as a soft-float argument. */
    __asm__("tail get_rx_tone_pwr_impl");
}
