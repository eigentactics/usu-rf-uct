/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Crystal-offset probe: listen on channel CHAN and, for every AP beacon, pair its
 * 64-bit TSF timestamp (bytes 24..31) with this board's receive time
 * (rx_ctrl.timestamp, microseconds from our own 40 MHz crystal).  A least-squares
 * fit of (tsf - local) against local gives our clock error relative to each AP in
 * ppm: positive means the AP clock runs faster than ours, so our crystal runs slow. */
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
#define SLOTS 16
typedef struct { uint8_t mac[6]; uint32_t n; int rssi; double x0, d0, xmax;
                 double sx, sy, sxx, sxy, syy; uint32_t last_local, wraps; } ap_t;
static ap_t aps[SLOTS];
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

static void rx(void *buf, wifi_promiscuous_pkt_type_t type)
{
    if (type != WIFI_PKT_MGMT) return;
    const wifi_promiscuous_pkt_t *p = buf;
    const uint8_t *h = p->payload;
    if (h[0] != 0x80 || p->rx_ctrl.sig_len < 36) return;
    uint64_t tsf = 0;
    for (int i = 7; i >= 0; i--) tsf = (tsf << 8) | h[24 + i];
    uint32_t local = p->rx_ctrl.timestamp;
    portENTER_CRITICAL_ISR(&lock);
    for (int i = 0; i < SLOTS; i++) {
        ap_t *a = &aps[i];
        if (a->n && memcmp(a->mac, h + 10, 6)) continue;
        if (!a->n) { memcpy(a->mac, h + 10, 6); a->x0 = local; a->d0 = (double)tsf - (double)local; a->last_local = local; }
        if (local < a->last_local) a->wraps++;
        a->last_local = local;
        double lx = (double)local + 4294967296.0 * a->wraps;
        double x = lx - a->x0, y = ((double)tsf - lx) - a->d0;
        a->n++; a->sx += x; a->sy += y; a->sxx += x * x; a->sxy += x * y; a->syy += y * y;
        if (x > a->xmax) a->xmax = x;
        a->rssi = p->rx_ctrl.rssi;
        break;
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
    wifi_promiscuous_filter_t f = { .filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT };
    esp_wifi_set_promiscuous_filter(&f);
    esp_wifi_set_promiscuous_rx_cb(rx);
    esp_wifi_set_promiscuous(true);
    esp_wifi_set_channel(CHAN, WIFI_SECOND_CHAN_NONE);
    static ap_t snap[SLOTS];
    for (unsigned t = 10;; t += 10) {
        vTaskDelay(pdMS_TO_TICKS(10000));
        portENTER_CRITICAL(&lock); memcpy(snap, aps, sizeof aps); portEXIT_CRITICAL(&lock);
        printf("PPM t=%us ch=%d\n", t, CHAN);
        for (int i = 0; i < SLOTS && snap[i].n; i++) {
            ap_t *a = &snap[i];
            if (a->n < 20) continue;
            double n = a->n, den = n * a->sxx - a->sx * a->sx;
            if (den <= 0) continue;
            double slope = (n * a->sxy - a->sx * a->sy) / den;
            double icpt = (a->sy - slope * a->sx) / n;
            double sse = a->syy - 2 * slope * a->sxy - 2 * icpt * a->sy + slope * slope * a->sxx
                         + 2 * slope * icpt * a->sx + n * icpt * icpt;
            printf("AP %02x:%02x:%02x:%02x:%02x:%02x n=%lu span=%.0fs rssi=%d ppm=%+.2f rms_us=%.1f\n",
                   a->mac[0], a->mac[1], a->mac[2], a->mac[3], a->mac[4], a->mac[5], (unsigned long)a->n,
                   a->xmax / 1e6, a->rssi, slope * 1e6, sse > 0 ? __builtin_sqrt(sse / n) : 0.0);
        }
    }
}
