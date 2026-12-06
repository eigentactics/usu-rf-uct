/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t total_gain_polling;
extern uint32_t total_fullband_polling;
extern uint32_t total_inband_polling;
extern uint32_t total_rssi_polling;
extern uint32_t priv_ep_polling;
extern uint32_t time_ep_polling;
extern uint32_t nesn_ep_polling;
extern uint32_t sn_ep_polling;
extern uint32_t crc_ep_polling;
extern uint32_t mic_ep_polling;
extern uint32_t len_ep_polling;
extern uint32_t type_ep_polling;
extern uint32_t cp_polling;
extern uint32_t total_p_polling;

extern void rw_le_v9_rx_per_syncw_service_polling(void);
extern void cmd_polling_dettach(uint32_t, uint32_t, void (*)(void));
extern void rf_rw_v9_le_disable(void);
extern int phy_printf(const char *, ...);

#define POLLING_WORD(symbol) (*(volatile uint32_t *)&(symbol))

uint32_t rw_le_v9_rx_per_syncw_polling_stop(void)
{
    cmd_polling_dettach(0, 0, rw_le_v9_rx_per_syncw_service_polling);
    rf_rw_v9_le_disable();

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031000u;
    *reg = *reg | UINT32_C(0x80000000);

    const uint32_t gain = POLLING_WORD(total_gain_polling);
    const uint32_t fullband = POLLING_WORD(total_fullband_polling);
    const uint32_t inband = POLLING_WORD(total_inband_polling);
    const uint32_t rssi = POLLING_WORD(total_rssi_polling);
    const uint32_t priv = POLLING_WORD(priv_ep_polling);
    const uint32_t time = POLLING_WORD(time_ep_polling);
    const uint32_t nesn = POLLING_WORD(nesn_ep_polling);
    const uint32_t sn = POLLING_WORD(sn_ep_polling);
    const uint32_t crc = POLLING_WORD(crc_ep_polling);
    const uint32_t mic = POLLING_WORD(mic_ep_polling);
    const uint32_t len = POLLING_WORD(len_ep_polling);
    const uint32_t type = POLLING_WORD(type_ep_polling);
    const uint32_t cp = POLLING_WORD(cp_polling);
    const uint32_t packets = POLLING_WORD(total_p_polling);

    const int result = phy_printf(
        "%x %x %x %x %x %x %x %x %x %x p %d %d %d %x\n",
        (unsigned int)packets, (unsigned int)cp, (unsigned int)type,
        (unsigned int)len, (unsigned int)crc, (unsigned int)mic,
        (unsigned int)sn, (unsigned int)nesn, (unsigned int)time,
        (unsigned int)priv, (int)rssi, (int)inband, (int)fullband,
        (unsigned int)gain);

    POLLING_WORD(total_gain_polling) = 0;
    POLLING_WORD(type_ep_polling) = 0;
    POLLING_WORD(len_ep_polling) = 0;
    POLLING_WORD(crc_ep_polling) = 0;
    POLLING_WORD(mic_ep_polling) = 0;
    POLLING_WORD(sn_ep_polling) = 0;
    POLLING_WORD(nesn_ep_polling) = 0;
    POLLING_WORD(time_ep_polling) = 0;
    POLLING_WORD(priv_ep_polling) = 0;
    POLLING_WORD(total_rssi_polling) = 0;
    POLLING_WORD(total_inband_polling) = 0;
    POLLING_WORD(total_fullband_polling) = 0;
    POLLING_WORD(total_p_polling) = 0;
    POLLING_WORD(cp_polling) = 0;

    return (uint32_t)result;
}
