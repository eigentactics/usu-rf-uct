/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t short_gi_enable;
extern uint8_t phy_tx_pwr_track_en;
extern uint8_t phy_tx_pwr_correct_en;
extern uint8_t tx_cbw40m_en;

extern uint32_t change_data_rate(uint32_t);
extern void rftest_set_chan(uint32_t, uint32_t);
extern void target_power_backoff(int32_t);
extern int phy_printf(const char *, ...);
extern void FillTxPacket(uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t);
extern void WifiTxStart(uint32_t, uint32_t, uint32_t, uint32_t,
                        uint32_t, uint32_t);
extern uint32_t remove_11b_4p8G_spur(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t esp_tx_func_org(void *input, uint32_t argc)
{
    const unsigned char *args = input;
    int32_t count = (int32_t)argc;
    uint32_t channel = *(const alias_u32 *)(args + 0);
    uint32_t rate = *(const alias_u32 *)(args + 4);
    int32_t backoff = count > 2 ? *(const signed char *)(args + 8) : 0;
    uint32_t gi = short_gi_enable;
    uint32_t tx_num = count > 5 ? *(const alias_u32 *)(args + 20) : 0;
    uint32_t converted_rate = change_data_rate(rate);
    uint32_t length;
    uint32_t delay;

    phy_tx_pwr_track_en = 1;
    phy_tx_pwr_correct_en = 1;

    if (count <= 3) {
        uint32_t overhead = rate <= 3 ? 200u : rate <= 7 ? 100u : 40u;
        uint32_t budget = converted_rate <= 19 ? 600u : 200u;
        length = ((budget - overhead) * converted_rate) >> 3;
    } else {
        length = *(const alias_u32 *)(args + 12);
    }

    if (count <= 4)
        delay = converted_rate <= 19 ? 1200u : 400u;
    else
        delay = *(const alias_u32 *)(args + 16);

    rftest_set_chan(channel & 0xffu, tx_cbw40m_en != 0 ? 2u : 0u);
    target_power_backoff(backoff);
    phy_printf("Wifi tx out: chan=%d, rate=0x%x, BK=%d, len=%d, delay=%d, tx_num=%d\n",
               (int)channel, (unsigned int)rate, (int)backoff,
               (int)length, (int)delay, (int)tx_num);

    FillTxPacket(length + 0x000a0000u, length, 0, rate, 0, gi << 28,
                 3, 2, 1, 52, 254, 24);
    WifiTxStart(rate + 0x000a0000u, tx_num, delay, tx_cbw40m_en, 0, 1);

    target_power_backoff(0);
    uint32_t status = *(volatile const uint32_t *)(uintptr_t)0x60033c68u;
    phy_printf("Tx Over 0x%x\n", (unsigned int)(status & 0xffu));
    return remove_11b_4p8G_spur(0, 0, 0);
}
