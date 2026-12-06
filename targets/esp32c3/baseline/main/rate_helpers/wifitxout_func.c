/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t short_gi_enable;
extern uint8_t fcc_mode_flag;
extern uint8_t phy_tx_pwr_track_en;
extern uint8_t phy_tx_pwr_correct_en;
extern uint8_t tx_cbw40m_en;
extern uint8_t phy_param[844];

extern int phy_printf(const char *, ...);
extern void rftest_set_chan(uint32_t, uint32_t);
extern void tx_cont_cfg(uint32_t);
extern void remove_11b_4p8G_spur(uint32_t, uint32_t, uint32_t);
extern void target_power_backoff(int32_t);
extern void FillTxPacket(uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t);
extern void WifiTxStart(uint32_t, uint32_t, uint32_t, uint32_t,
                        uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t wifitxout_func(void *args, uint32_t argc)
{
    const alias_u32 *words = args;
    const uint32_t channel = words[0];
    const uint32_t rate = words[1];
    int32_t backoff = 0;

    if (argc > 2u && argc <= (uint32_t)INT32_MAX) {
        const uint8_t byte = ((const uint8_t *)args)[8];
        backoff = (int32_t)byte - ((byte & 0x80u) ? 256 : 0);
    }

    const uint32_t gi = short_gi_enable;
    fcc_mode_flag = 1;
    phy_tx_pwr_track_en = 1;
    phy_tx_pwr_correct_en = 1;

    phy_printf("Wifi tx out: channel=%d, rate=0x%x, BK=%d, length=%d, delay=%d\n",
               (int32_t)channel, rate, backoff, 4095, 0);
    rftest_set_chan((uint8_t)channel, tx_cbw40m_en != 0 ? 2u : 0u);

    volatile uint32_t *const tx_reg =
        (volatile uint32_t *)(uintptr_t)0x6001c400u;
    const uint32_t field_mask = 0x6000u;
    uint32_t saved_field = 0;

    if (channel == 14u) {
        tx_cont_cfg(2);
        saved_field = *tx_reg & field_mask;
        const uint32_t current = *tx_reg;
        *tx_reg = (current & ~field_mask) | 0x2000u;
    } else {
        tx_cont_cfg(phy_param[0x31e] == 0 ? 1u : 0u);
    }

    remove_11b_4p8G_spur(1, 2, 30);
    target_power_backoff(backoff);
    FillTxPacket(0x000a0fffu, 4095, 0, rate, 0, gi << 28,
                 1, 2, 3, 4, 5, 6);
    WifiTxStart(0x000a0000u + rate, 0, 0, tx_cbw40m_en, 0, 1);

    if (channel == 14u) {
        const uint32_t current = *tx_reg;
        *tx_reg = (current & ~field_mask) | saved_field;
    }

    remove_11b_4p8G_spur(0, 0, 0);
    tx_cont_cfg(0);
    target_power_backoff(0);

    const uint32_t status =
        *(volatile const uint32_t *)(uintptr_t)0x60033c68u;
    return (uint32_t)phy_printf("Tx Over\n", (int)(uint8_t)status,
                                rate, 4095, gi);
}
