/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

/* Use the RV32 ABI return register even for callees whose public API is void. */
extern uint32_t start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
extern uint32_t txon_set(uint32_t);
extern uint32_t set_chan_freq_sub(uint32_t);
extern uint32_t ets_delay_us(uint32_t);

/* The clone has no logical argument; this passes through the incoming a0. */
extern uint32_t txon_set_part_6(uint32_t) __asm__("txon_set.part.6");

uint32_t rf_freq_debug(uint32_t freq1, uint32_t freq2, uint32_t delay,
                       uint32_t num, uint32_t freq_en, uint32_t tx_en,
                       uint32_t pwr_index)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60006000u;
    uint32_t first = *reg;
    uint32_t field = (((first >> 18) & 0xffu) + 16u + pwr_index) << 10;
    uint32_t second = *reg;
    *reg = (second & 0xfffc03ffu) | (field & 0x0003fc00u);
    uint32_t third = *reg;
    *reg = third | 2u;

    phy_printf("freq1=%d,freq2=%d,delay=%d,num=%d,freq_en=%x,tx_en=%x,pwr_index=%d\n",
               (int)freq1, (int)freq2, (int)delay, (int)num,
               (unsigned int)freq_en, (unsigned int)tx_en, (int)pwr_index);

    uint32_t a0 = start_tx_tone_step(1, 32, 60, 0, 0, 0);
    if (tx_en & 1u)
        a0 = txon_set_part_6(a0);

    uint16_t i = 0;
    while ((uint32_t)i != num) {
        if (tx_en & 2u)
            (void)txon_set_part_6(a0);

        if (freq_en & 1u) {
            uint32_t chan_a0 = set_chan_freq_sub(freq1);
            if (tx_en & 4u)
                (void)txon_set_part_6(chan_a0);
            (void)ets_delay_us(delay);
        }

        if (freq_en & 2u) {
            (void)set_chan_freq_sub(freq2);
            (void)ets_delay_us(delay);
        }

        if (tx_en & 8u)
            (void)txon_set(0);

        i = (uint16_t)(i + 1u);
        a0 = ets_delay_us(1000);
    }

    if (tx_en & 16u)
        return txon_set(0);
    return a0;
}
