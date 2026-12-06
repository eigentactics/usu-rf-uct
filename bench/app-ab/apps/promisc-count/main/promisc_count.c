/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Receive-only promiscuous frame counter (app-ab-03).
 *
 * Wi-Fi mode NULL plus promiscuous receive with every filter on (management, control, data,
 * misc, FCS-failed; all control subtypes). The board never transmits or injects. Every
 * CONFIG_APP_PROMISC_WINDOW_S seconds it prints the window's counts and clears them:
 *
 *   WIN <n> ms=<window> ch=<ch> all=<frames> fail=<FCS-failed> short=<sig_len<24>
 *       cb=<mgmt>,<ctrl>,<data>,<misc>   (callback packet type)
 *   TS <n> <type 0..2> c0,c1,...,c15        intact frames by frame-control type and subtype
 *   RH <n> b0,...,b39                       intact-frame RSSI histogram, 2 dB bins from -100 dBm
 *                                           (bin 0 also holds < -100, bin 39 >= -22)
 *   RATE <n> r0,...,r31 HT m0,...,m7 HT40=<n> AMPDU=<n>   non-HT rate code / HT MCS of intact frames
 *   NF <n> sum=<noise floor sum> n=<frames>
 *
 * Counts are of intact frames (rx_state 0) unless noted; type and subtype are not trusted for
 * FCS-failed frames, which are counted only in fail. */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"

#define CHAN CONFIG_APP_PROMISC_CHANNEL
#define BINS 40

typedef struct {
    uint32_t all, fail, shortf, cb[4];
    uint32_t ts[3][16];
    uint32_t rh[BINS];
    uint32_t rate[32], mcs[8], ht40, ampdu, ht_other;
    int32_t nf_sum;
    uint32_t nf_n;
} counts_t;

static counts_t c;
#if CONFIG_APP_PROMISC_DETAIL
/* Diagnostic variant only: beacons per transmitter, and one record per QoS-null / RTS frame. */
#define TXS 48
typedef struct { uint8_t mac[6]; uint8_t used; uint32_t n; int32_t rssi_sum; } tx_t;
typedef struct { uint8_t fc0, fc1, rate, sig_mode, mcs; int8_t rssi; uint16_t len; uint8_t a1[6], a2[6]; uint32_t ts; } rec_t;
static tx_t txs[TXS], txsnap[TXS];
static rec_t recs[128], recsnap[128];
static uint32_t nrec, lost_rec;
static void detail(const wifi_promiscuous_pkt_t *p, const uint8_t *h, int ftype, int sub)
{
    if (ftype == 0 && sub == 8 && p->rx_ctrl.sig_len >= 16) {
        tx_t *free_slot = NULL, *t = NULL;
        for (int i = 0; i < TXS && !t; i++) {
            if (txs[i].used && memcmp(txs[i].mac, h + 10, 6) == 0) t = &txs[i];
            else if (!txs[i].used && !free_slot) free_slot = &txs[i];
        }
        if (!t && free_slot) { t = free_slot; memcpy(t->mac, h + 10, 6); t->used = 1; }
        if (t) { t->n++; t->rssi_sum += p->rx_ctrl.rssi; }
    }
    if ((ftype == 2 && sub == 12) || (ftype == 1 && sub == 11)) {
        if (nrec >= 128) { lost_rec++; return; }
        rec_t *r = &recs[nrec++];
        r->fc0 = h[0]; r->fc1 = h[1]; r->rate = p->rx_ctrl.rate; r->sig_mode = p->rx_ctrl.sig_mode;
        r->mcs = p->rx_ctrl.mcs; r->rssi = p->rx_ctrl.rssi; r->len = p->rx_ctrl.sig_len; r->ts = p->rx_ctrl.timestamp;
        memcpy(r->a1, h + 4, 6);
        if (p->rx_ctrl.sig_len >= 16) memcpy(r->a2, h + 10, 6); else memset(r->a2, 0, 6);
    }
}
#endif
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

static void rx(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *p = buf;
    const uint8_t *h = p->payload;
    int bad = p->rx_ctrl.rx_state != 0;
    portENTER_CRITICAL_ISR(&lock);
    c.all++;
    if (type <= WIFI_PKT_MISC) c.cb[type]++;
    if (bad) {
        c.fail++;
    } else if (p->rx_ctrl.sig_len < 10 && type != WIFI_PKT_CTRL) {
        c.shortf++;
    } else {
        int ftype = (h[0] >> 2) & 3, sub = h[0] >> 4;
        if (ftype < 3) c.ts[ftype][sub]++;
#if CONFIG_APP_PROMISC_DETAIL
        detail(p, h, ftype, sub);
#endif
        int bin = (p->rx_ctrl.rssi + 100) / 2;
        if (bin < 0) bin = 0;
        if (bin >= BINS) bin = BINS - 1;
        c.rh[bin]++;
        if (p->rx_ctrl.sig_mode == 0) {
            c.rate[p->rx_ctrl.rate & 31]++;
        } else if (p->rx_ctrl.mcs < 8) {
            c.mcs[p->rx_ctrl.mcs]++;
        } else {
            c.ht_other++;
        }
        c.ht40 += p->rx_ctrl.cwb;
        c.ampdu += p->rx_ctrl.aggregation;
        c.nf_sum += p->rx_ctrl.noise_floor;
        c.nf_n++;
    }
    portEXIT_CRITICAL_ISR(&lock);
}

static void list(char *out, size_t size, const uint32_t *v, int n)
{
    size_t k = 0;
    for (int i = 0; i < n && k < size; i++) k += snprintf(out + k, size - k, "%s%lu", i ? "," : "", (unsigned long)v[i]);
}

void app_main(void)
{
    usb_serial_jtag_driver_config_t usj = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&usj);
    usb_serial_jtag_vfs_use_driver();
    setvbuf(stdout, NULL, _IOLBF, 0);
    nvs_flash_init();
    esp_event_loop_create_default();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_NULL));
    ESP_ERROR_CHECK(esp_wifi_start());
    wifi_promiscuous_filter_t f = {.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_CTRL |
                                                  WIFI_PROMIS_FILTER_MASK_DATA | WIFI_PROMIS_FILTER_MASK_MISC |
                                                  WIFI_PROMIS_FILTER_MASK_FCSFAIL};
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_filter(&f));
    wifi_promiscuous_filter_t cf = {.filter_mask = WIFI_PROMIS_CTRL_FILTER_MASK_ALL};
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_ctrl_filter(&cf));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_rx_cb(rx));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CHAN, WIFI_SECOND_CHAN_NONE));
    wifi_promiscuous_filter_t got = {0}, gotc = {0};
    esp_wifi_get_promiscuous_filter(&got);
    esp_wifi_get_promiscuous_ctrl_filter(&gotc);
    uint8_t primary;
    wifi_second_chan_t second;
    esp_wifi_get_channel(&primary, &second);
    printf("PROMISC ready ch=%d filter=0x%lx ctrl=0x%lx window_s=%d receive-only\n", primary,
           (unsigned long)got.filter_mask, (unsigned long)gotc.filter_mask, CONFIG_APP_PROMISC_WINDOW_S);
    static counts_t s;
    static char line[700];
    int64_t last = esp_timer_get_time();
    TickType_t wake = xTaskGetTickCount();
    for (uint32_t n = 1;; n++) {
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(CONFIG_APP_PROMISC_WINDOW_S * 1000));
        portENTER_CRITICAL(&lock);
        int64_t now = esp_timer_get_time();
        s = c;
        memset(&c, 0, sizeof c);
#if CONFIG_APP_PROMISC_DETAIL
        memcpy(txsnap, txs, sizeof txs);
        memset(txs, 0, sizeof txs);
        uint32_t nsnap = nrec, lsnap = lost_rec;
        memcpy(recsnap, recs, nsnap * sizeof recs[0]);
        nrec = lost_rec = 0;
#endif
        portEXIT_CRITICAL(&lock);
        printf("WIN %lu ms=%lu ch=%d all=%lu fail=%lu short=%lu cb=%lu,%lu,%lu,%lu\n", (unsigned long)n,
               (unsigned long)((now - last) / 1000), CHAN, (unsigned long)s.all, (unsigned long)s.fail,
               (unsigned long)s.shortf, (unsigned long)s.cb[0], (unsigned long)s.cb[1], (unsigned long)s.cb[2],
               (unsigned long)s.cb[3]);
        last = now;
        for (int t = 0; t < 3; t++) {
            list(line, sizeof line, s.ts[t], 16);
            printf("TS %lu %d %s\n", (unsigned long)n, t, line);
        }
        list(line, sizeof line, s.rh, BINS);
        printf("RH %lu %s\n", (unsigned long)n, line);
        list(line, sizeof line, s.rate, 32);
        size_t k = strlen(line);
        k += snprintf(line + k, sizeof line - k, " HT ");
        list(line + k, sizeof line - k, s.mcs, 8);
        k = strlen(line);
        snprintf(line + k, sizeof line - k, " HTX=%lu HT40=%lu AMPDU=%lu", (unsigned long)s.ht_other,
                 (unsigned long)s.ht40, (unsigned long)s.ampdu);
        printf("RATE %lu %s\n", (unsigned long)n, line);
        printf("NF %lu sum=%ld n=%lu\n", (unsigned long)n, (long)s.nf_sum, (unsigned long)s.nf_n);
#if CONFIG_APP_PROMISC_DETAIL
        for (int i = 0; i < TXS; i++)
            if (txsnap[i].used)
                printf("BCN %lu %02x:%02x:%02x:%02x:%02x:%02x n=%lu rssi_sum=%ld\n", (unsigned long)n, txsnap[i].mac[0],
                       txsnap[i].mac[1], txsnap[i].mac[2], txsnap[i].mac[3], txsnap[i].mac[4], txsnap[i].mac[5],
                       (unsigned long)txsnap[i].n, (long)txsnap[i].rssi_sum);
        for (uint32_t i = 0; i < nsnap; i++) {
            rec_t *r = &recsnap[i];
            printf("F %lu fc=%02x%02x rssi=%d rate=%u sig=%u mcs=%u len=%u ts=%lu a1=%02x:%02x:%02x:%02x:%02x:%02x "
                   "a2=%02x:%02x:%02x:%02x:%02x:%02x\n", (unsigned long)n, r->fc0, r->fc1, r->rssi, r->rate, r->sig_mode,
                   r->mcs, r->len, (unsigned long)r->ts, r->a1[0], r->a1[1], r->a1[2], r->a1[3], r->a1[4], r->a1[5],
                   r->a2[0], r->a2[1], r->a2[2], r->a2[3], r->a2[4], r->a2[5]);
        }
        printf("FLOST %lu n=%lu\n", (unsigned long)n, (unsigned long)lsnap);
#endif
    }
}
