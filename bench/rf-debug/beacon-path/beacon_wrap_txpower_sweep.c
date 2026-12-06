/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Count what the SoftAP beacon path thinks it is doing (retail blobs, linker --wrap).
 *   tick:   ieee80211_hostap_send_beacon_process (timer-driven, one per intended beacon)
 *   submit: ic_tx_pkt calls made from inside a tick, and their return codes
 *   txcb:   ieee80211_hostapd_beacon_txcb (TX completion; re-arms the next tick)
 * Prints one line per second. */
#include <stdio.h>
#include <stdint.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_timer.h"
#include "esp_wifi.h"
extern void __real_ieee80211_hostap_send_beacon_process(uint32_t, uint32_t, uint32_t, uint32_t);
extern int __real_ic_tx_pkt(void *, uint32_t, uint32_t, uint32_t);
extern void __real_ieee80211_hostapd_beacon_txcb(uint32_t, uint32_t, uint32_t, uint32_t);
static volatile uint32_t ticks, submits, submit_fail, txcbs, in_tick;
static volatile int last_rc;
static volatile int64_t t_tick, lat_sum, lat_max, lat_n;
void __wrap_ieee80211_hostap_send_beacon_process(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    ticks++;
    t_tick = esp_timer_get_time();
    in_tick = 1;
    __real_ieee80211_hostap_send_beacon_process(a, b, c, d);
    in_tick = 0;
}
int __wrap_ic_tx_pkt(void *eb, uint32_t b, uint32_t c, uint32_t d)
{
    int rc = __real_ic_tx_pkt(eb, b, c, d);
    if (in_tick) {
        submits++;
        if (rc != 0) { submit_fail++; last_rc = rc; }
    }
    return rc;
}
void __wrap_ieee80211_hostapd_beacon_txcb(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    txcbs++;
    int64_t lat = esp_timer_get_time() - t_tick;
    lat_sum += lat; lat_n++;
    if (lat > lat_max) lat_max = lat;
    __real_ieee80211_hostapd_beacon_txcb(a, b, c, d);
}
static void report(void *arg)
{
    uint32_t pt = 0, ps = 0, pf = 0, pc = 0;
    static const int8_t levels[] = {80, 60, 40, 20, 8};   /* 0.25 dBm units: 20, 15, 10, 5, 2 dBm */
    for (unsigned sec = 1;; sec++) {
        if ((sec - 1) % 10 == 0) {
            int8_t want = levels[((sec - 1) / 10) % 5], got = 0;
            esp_wifi_set_max_tx_power(want);
            esp_wifi_get_max_tx_power(&got);
            printf("TXPOW sec=%u set=%d got=%d (%.2f dBm)\n", sec, want, got, got / 4.0);
        }
        vTaskDelay(pdMS_TO_TICKS(1000));
        uint32_t t = ticks, s = submits, f = submit_fail, c = txcbs;
        int64_t n = lat_n, sum = lat_sum, mx = lat_max;
        lat_n = 0; lat_sum = 0; lat_max = 0;
        printf("BCN %u ticks=%lu submit=%lu fail=%lu(last_rc=%d) txcb=%lu lat_avg_us=%lld lat_max_us=%lld\n", sec,
               (unsigned long)(t - pt), (unsigned long)(s - ps), (unsigned long)(f - pf), last_rc,
               (unsigned long)(c - pc), n ? sum / n : -1LL, n ? mx : -1LL);
        pt = t; ps = s; pf = f; pc = c;
        if (0) {
            printf("STATIS begin %u\n", sec);
            esp_wifi_statis_dump(WIFI_STATIS_RXTX | WIFI_STATIS_HW | WIFI_STATIS_BUFFER);
            printf("STATIS end %u\n", sec);
        }
    }
}
void beacon_wrap_start(void) { xTaskCreate(report, "bcnrep", 3072, NULL, 3, NULL); }
