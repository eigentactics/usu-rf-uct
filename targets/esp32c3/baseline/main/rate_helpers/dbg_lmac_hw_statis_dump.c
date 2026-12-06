/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <inttypes.h>

#include "pp/debug.h"

extern void wifi_log(int, int, int, const char *, ...);

static inline uint32_t read_hw_stat(uintptr_t address)
{
    return *(volatile uint32_t *)address;
}

void dbg_lmac_hw_statis_dump(void)
{
    uint32_t v0, v1, v2, v3, v4, v5, v6, v7;

    wifi_log(6, 0x80000, 3, "");
    wifi_log(6, 0x80000, 3, " Hardware:");

    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s",
             "rxbufbk", "rxcckerr", "ofdmerr", "rx_agc",
             "rxsf", "rx_abort", "rx_fcs", "fifofull");

    v0 = read_hw_stat(WIFI_MAC_STAT_RXCCKERR_REG);
    v1 = read_hw_stat(WIFI_MAC_STAT_OFDMERR_REG);
    v2 = read_hw_stat(WIFI_MAC_STAT_RX_AGC_REG);
    v3 = read_hw_stat(WIFI_MAC_STAT_RXSF_REG);
    v4 = read_hw_stat(WIFI_MAC_STAT_RX_ABORT_REG);
    v5 = read_hw_stat(WIFI_MAC_STAT_RX_FCS_REG);
    v6 = read_hw_stat(WIFI_MAC_STAT_FIFOFULL_REG);

    wifi_log(6, 0x80000, 3,
             " %-8x %-8x %-8x %-8x %-8x %-8x %-8x %-8x",
             0, v0, v1, v2, v3, v4, v5, v6);

    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s",
             "afull", "rx_oth", "tkiperr", "samebm",
             "ack_int", "rts_int", "cts_int", "rifs_int");

    v0 = read_hw_stat(WIFI_MAC_STAT_AFULL_REG);
    v1 = read_hw_stat(WIFI_MAC_STAT_RX_OTH_REG);
    v2 = read_hw_stat(WIFI_MAC_STAT_TKIPERR_REG);
    v3 = read_hw_stat(WIFI_MAC_STAT_SAMEBM_REG);
    v4 = read_hw_stat(WIFI_MAC_STAT_ACK_INT_REG);
    v5 = read_hw_stat(WIFI_MAC_STAT_RTS_INT_REG);

    wifi_log(6, 0x80000, 3,
             " %-8x %-8x %-8x %-8x %-8x %-8x %-8x %-8x",
             0, v0, v1, v2, v3, v4, v5, 0);

    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s",
             "blockerr", "hoperr", "txrts", "txcts", "track",
             "trcts", "trigger", "txhung", "panic");

    v0 = read_hw_stat(WIFI_MAC_STAT_BLOCKERR_REG);
    v1 = read_hw_stat(WIFI_MAC_STAT_HOPERR_REG);
    v2 = read_hw_stat(WIFI_MAC_STAT_TXRTS_REG);
    v3 = read_hw_stat(WIFI_MAC_STAT_TXCTS_REG);
    v4 = read_hw_stat(WIFI_MAC_STAT_TRACK_REG);
    v5 = read_hw_stat(WIFI_MAC_STAT_TRCTS_REG);
    v6 = read_hw_stat(WIFI_MAC_STAT_TRIGGER_REG);
    v7 = read_hw_stat(WIFI_MAC_STAT_TXHUNG_REG);

    wifi_log(6, 0x80000, 3,
             " %-8x %-8x %-8x %-8x %-8x %-8x %-8x %-8x %-8x",
             0, v0, v1, v2, v3, v4, v5, v6, v7);
}
