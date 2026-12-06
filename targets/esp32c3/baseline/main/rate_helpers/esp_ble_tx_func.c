/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t short_log_en;
extern int phy_printf(const char *, ...);
extern uint32_t ble_chan_trans(uint32_t);
extern void rw_le_v9_testmode_tx(uint32_t, uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t, uint32_t);

uint32_t esp_ble_tx_func(uint32_t power, uint32_t channel, uint32_t length,
                         uint32_t data_type, uint32_t sync_word,
                         uint32_t rate, uint32_t tx_count)
{
    const char *format = short_log_en
        ? "ble_tx:pwr=%d,chan=%d,len=%d,type=%d,syncw=0x%x,rate=%d,txnum=%d,hoop_en=%d\n"
        : "fcc_le_tx_syncw: txpwr=%d,chan=%d,len=%d,data_type=%d,syncw=0x%x,rate=%d,tx_num=%d,hoop_en=%d\n";

    phy_printf(format, (int)power, (int)channel, (int)length, (int)data_type,
               (unsigned int)sync_word, (int)rate, (int)tx_count, 0);

    uint32_t translated_channel = ble_chan_trans(channel);
    rw_le_v9_testmode_tx(power, translated_channel, length, data_type,
                         sync_word, rate, tx_count);

    uint32_t status = *(volatile uint32_t *)(uintptr_t)0x600310d4u;
    return (uint32_t)phy_printf("TX done! %x\n", (unsigned int)status);
}
