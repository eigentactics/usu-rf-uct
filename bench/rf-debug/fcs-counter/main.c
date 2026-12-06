/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* FCS-aware counter: promiscuous on CHAN, all frame types including FCS failures.
 * Each second: frames from the DUT address (good / FCS-failed), and every frame
 * received strongly (rssi >= STRONG dBm, i.e. from a board a few cm away),
 * split good / FCS-failed, with their RSSI range and PHY rate code. */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "nvs_flash.h"
#ifndef CHAN
#define CHAN 6
#endif
#define STRONG (-55)
static const uint8_t dut[6] = {0x30, 0xed, 0xa0, 0x5c, 0x12, 0x0d};
typedef struct { uint32_t all, fail, dut_ok_bcn, dut_ok_other, dut_fail, strong_ok, strong_fail;
                 int smin, smax; uint32_t rates[32]; } stat_t;
static stat_t st;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

static void rx(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *p = buf;
    const uint8_t *h = p->payload;
    int rssi = p->rx_ctrl.rssi, bad = p->rx_ctrl.rx_state != 0;
    int from_dut = p->rx_ctrl.sig_len >= 16 && memcmp(h + 10, dut, 6) == 0;
    portENTER_CRITICAL_ISR(&lock);
    st.all++;
    if (bad) st.fail++;
    if (from_dut) {
        if (bad) st.dut_fail++;
        else if (h[0] == 0x80) st.dut_ok_bcn++;
        else st.dut_ok_other++;
    }
    if (rssi >= STRONG) {
        if (bad) st.strong_fail++; else st.strong_ok++;
        if (rssi < st.smin) st.smin = rssi;
        if (rssi > st.smax) st.smax = rssi;
        st.rates[p->rx_ctrl.rate & 31]++;
    }
    portEXIT_CRITICAL_ISR(&lock);
}

void app_main(void)
{
    nvs_flash_init();
    esp_event_loop_create_default();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    esp_wifi_set_storage(WIFI_STORAGE_RAM);
    esp_wifi_set_mode(WIFI_MODE_NULL);
    esp_wifi_start();
    wifi_promiscuous_filter_t f = { .filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_CTRL |
                                    WIFI_PROMIS_FILTER_MASK_DATA | WIFI_PROMIS_FILTER_MASK_MISC |
                                    WIFI_PROMIS_FILTER_MASK_FCSFAIL };
    esp_wifi_set_promiscuous_filter(&f);
    wifi_promiscuous_filter_t cf = { .filter_mask = WIFI_PROMIS_CTRL_FILTER_MASK_ALL };
    esp_wifi_set_promiscuous_ctrl_filter(&cf);
    esp_wifi_set_promiscuous_rx_cb(rx);
    esp_wifi_set_promiscuous(true);
    esp_wifi_set_channel(CHAN, WIFI_SECOND_CHAN_NONE);
    for (unsigned sec = 1;; sec++) {
        stat_t s;
        portENTER_CRITICAL(&lock);
        st.smin = 0; st.smax = -128;
        portEXIT_CRITICAL(&lock);
        vTaskDelay(pdMS_TO_TICKS(1000));
        portENTER_CRITICAL(&lock); s = st; memset(&st, 0, sizeof st); st.smin = 0; st.smax = -128; portEXIT_CRITICAL(&lock);
        char rates[96] = ""; int k = 0;
        for (int r = 0; r < 32 && k < 80; r++) if (s.rates[r]) k += snprintf(rates + k, sizeof rates - k, " r%d:%lu", r, (unsigned long)s.rates[r]);
        printf("FCS %u all=%lu fail=%lu | dut ok_bcn=%lu ok_other=%lu fail=%lu | strong ok=%lu fail=%lu rssi[%d..%d]%s\n",
               sec, (unsigned long)s.all, (unsigned long)s.fail, (unsigned long)s.dut_ok_bcn,
               (unsigned long)s.dut_ok_other, (unsigned long)s.dut_fail, (unsigned long)s.strong_ok,
               (unsigned long)s.strong_fail, s.smin, s.smax, rates);
    }
}
