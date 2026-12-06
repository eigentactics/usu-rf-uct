/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_empty_txq(int);
extern void scan_flush_all_tx_buf(int);
extern void ic_stop_sw_txq(void);

int wifi_stop_sw_txq(void)
{
    wifi_log(1, 1, 3, "flush txq");
    ieee80211_empty_txq(0);
    ieee80211_empty_txq(1);
    scan_flush_all_tx_buf(0);
    ic_stop_sw_txq();
    return 0;
}
