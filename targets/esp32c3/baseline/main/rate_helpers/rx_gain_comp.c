/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern void chip_v7_set_chan(int32_t channel, uint32_t mode);
extern void pbus_rx_dco_cal(uint32_t, uint32_t *, uint32_t, uint32_t, uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern uint32_t get_iq_est_pwr(void);
extern void stop_tx_tone(uint32_t);
extern int phy_printf(const char *, ...);

typedef void (*phy_fn0)(void);
typedef void (*phy_fn1)(uint32_t);
typedef void (*phy_fn3)(uint32_t, uint32_t, uint32_t);

uint32_t rx_gain_comp(void)
{
    uint32_t dco[2] = { UINT32_C(0x01000100), UINT32_C(0x01000100) };
    uint32_t power[14];
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x6000607c;
    int result = 0;

    ((phy_fn0)g_phyFuns[117])();
    ((phy_fn1)g_phyFuns[121])(0);
    ((phy_fn1)g_phyFuns[9])(1);

    *reg |= UINT32_C(0x08000000);
    *reg &= UINT32_C(0xefffffff);
    *reg &= UINT32_C(0xffffefff);

    for (int32_t channel = 1; channel <= 14; ++channel) {
        chip_v7_set_chan(channel, 0);
        ((phy_fn3)g_phyFuns[115])(1, 1, 497);
        ((phy_fn3)g_phyFuns[7])(0, 464, 0);
        pbus_rx_dco_cal(4000, dco, 10, 0, 0);
        start_tx_tone_step(1, 128, 80, 0, 0, 0);
        ets_delay_us(1);
        power[channel - 1] = get_iq_est_pwr();
        stop_tx_tone(0);
    }

    ((phy_fn1)g_phyFuns[9])(0);
    *reg |= UINT32_C(0x10000000);
    *reg |= UINT32_C(0x00001000);
    ((phy_fn1)g_phyFuns[121])(0);
    ((phy_fn0)g_phyFuns[118])();

    for (unsigned i = 0; i < 14; ++i)
        result = phy_printf("%d,", (int)power[i]);

    return (uint32_t)result;
}
