/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Promiscuous beacon counter: channel CHAN, management frames only.  Every
 * second prints, per transmitter (addr2) seen in that second, the number of
 * beacons and probe responses received and their mean RSSI. */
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
#define SLOTS 32
typedef struct { uint8_t mac[6]; uint32_t beacons, probes; int32_t rssi_sum; } slot_t;
static slot_t slots[SLOTS];
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static uint32_t frames;

static void rx(void *buf, wifi_promiscuous_pkt_type_t type)
{
    if (type != WIFI_PKT_MGMT) return;
    const wifi_promiscuous_pkt_t *p = buf;
    const uint8_t *h = p->payload;
    uint8_t fc = h[0];
    int beacon = fc == 0x80, probe = fc == 0x50;
    portENTER_CRITICAL_ISR(&lock);
    frames++;
    if (beacon || probe) {
        for (int i = 0; i < SLOTS; i++) {
            if (slots[i].beacons + slots[i].probes == 0 || memcmp(slots[i].mac, h + 10, 6) == 0) {
                memcpy(slots[i].mac, h + 10, 6);
                slots[i].beacons += beacon;
                slots[i].probes += probe;
                slots[i].rssi_sum += p->rx_ctrl.rssi;
                break;
            }
        }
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
    static slot_t snap[SLOTS];
    for (uint32_t sec = 1;; sec++) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        uint32_t n;
        portENTER_CRITICAL(&lock);
        memcpy(snap, slots, sizeof slots);
        memset(slots, 0, sizeof slots);
        n = frames; frames = 0;
        portEXIT_CRITICAL(&lock);
        printf("SEC %lu ch=%d mgmt=%lu\n", (unsigned long)sec, CHAN, (unsigned long)n);
        for (int i = 0; i < SLOTS && snap[i].beacons + snap[i].probes; i++) {
            const uint8_t *m = snap[i].mac;
            printf("BSS %02x:%02x:%02x:%02x:%02x:%02x b=%lu p=%lu rssi=%ld\n", m[0], m[1], m[2], m[3], m[4], m[5],
                   (unsigned long)snap[i].beacons, (unsigned long)snap[i].probes,
                   (long)(snap[i].rssi_sum / (int32_t)(snap[i].beacons + snap[i].probes)));
        }
    }
}
