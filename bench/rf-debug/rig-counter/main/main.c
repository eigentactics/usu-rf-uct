/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Standing receive-only rig counter (adventure board on $RIG_HOST_2).
 *
 * Wi-Fi mode NULL plus promiscuous receive: the board never transmits. It counts every frame,
 * FCS failures included, on one channel and reports once a second:
 *
 *   CNT <sec> ch=<n> ms=<window> all=<n> fail=<n> strong_ok=<n> strong_fail=<n>
 *   TX <addr2> b=<beacons> p=<probe responses> ok=<good frames> fail=<FCS-failed frames> rssi=<mean>
 *
 * "strong" is RSSI >= STRONG dBm, i.e. a board a few cm away. A TX row exists for each
 * transmitter heard intact recently; FCS-failed frames are added to the row of their (possibly
 * intact) addr2 but never create one, so corrupted addresses do not fill the table.
 * A line "ch N" (1-13) on the console retunes it and prints "CH N". Rates are count / ms. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#ifndef CHAN
#define CHAN 6
#endif
#define STRONG (-55)
#define SLOTS 48
typedef struct { uint8_t mac[6]; uint8_t used; uint32_t beacons, probes, ok, fail; int32_t rssi_sum; } slot_t;
typedef struct { uint32_t all, fail, strong_ok, strong_fail; } totals_t;
static slot_t slots[SLOTS];
static totals_t totals;
static volatile int channel = CHAN;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

static slot_t *find(const uint8_t *mac, int create)
{
    slot_t *free_slot = NULL;
    for (int i = 0; i < SLOTS; i++) {
        if (slots[i].used && memcmp(slots[i].mac, mac, 6) == 0) return &slots[i];
        if (!slots[i].used && !free_slot) free_slot = &slots[i];
    }
    if (!create || !free_slot) return NULL;
    memset(free_slot, 0, sizeof *free_slot);
    memcpy(free_slot->mac, mac, 6);
    free_slot->used = 1;
    return free_slot;
}

static void rx(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *p = buf;
    const uint8_t *h = p->payload;
    int rssi = p->rx_ctrl.rssi, bad = p->rx_ctrl.rx_state != 0;
    portENTER_CRITICAL_ISR(&lock);
    totals.all++;
    if (bad) totals.fail++;
    if (rssi >= STRONG) {
        if (bad) totals.strong_fail++; else totals.strong_ok++;
    }
    if (p->rx_ctrl.sig_len >= 16) {
        slot_t *s = find(h + 10, !bad);
        if (s) {
            if (bad) {
                s->fail++;
            } else {
                s->ok++;
                s->beacons += h[0] == 0x80;
                s->probes += h[0] == 0x50;
                s->rssi_sum += rssi;
            }
        }
    }
    portEXIT_CRITICAL_ISR(&lock);
}

static void console(void *arg)
{
    char line[32];
    size_t n = 0;
    for (;;) {
        char c;
        if (usb_serial_jtag_read_bytes(&c, 1, portMAX_DELAY) != 1) continue;
        if (c != '\n' && c != '\r') {
            if (n < sizeof line - 1) line[n++] = c;
            continue;
        }
        line[n] = 0;
        n = 0;
        if (strncmp(line, "ch ", 3) == 0) {
            int ch = atoi(line + 3);
            if (ch >= 1 && ch <= 13 && esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE) == ESP_OK) {
                channel = ch;
                portENTER_CRITICAL(&lock);
                memset(slots, 0, sizeof slots);
                memset(&totals, 0, sizeof totals);
                portEXIT_CRITICAL(&lock);
                printf("CH %d\n", ch);
            } else {
                printf("CH? %s\n", line);
            }
        }
    }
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
    xTaskCreate(console, "console", 3072, NULL, 5, NULL);
    printf("RIGCOUNTER ch=%d receive-only\n", CHAN);
    static slot_t snap[SLOTS];
    int64_t last = esp_timer_get_time();
    for (uint32_t sec = 1;; sec++) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        totals_t t;
        portENTER_CRITICAL(&lock);
        int64_t now = esp_timer_get_time();
        memcpy(snap, slots, sizeof slots);
        t = totals;
        memset(&totals, 0, sizeof totals);
        for (int i = 0; i < SLOTS; i++) {
            /* Keep a transmitter's row while it is heard intact; free it after a silent second. */
            slots[i].used = slots[i].used && slots[i].ok != 0;
            slots[i].beacons = slots[i].probes = slots[i].ok = slots[i].fail = 0;
            slots[i].rssi_sum = 0;
        }
        portEXIT_CRITICAL(&lock);
        printf("CNT %lu ch=%d ms=%lu all=%lu fail=%lu strong_ok=%lu strong_fail=%lu\n", (unsigned long)sec, channel,
               (unsigned long)((now - last) / 1000), (unsigned long)t.all, (unsigned long)t.fail,
               (unsigned long)t.strong_ok, (unsigned long)t.strong_fail);
        last = now;
        for (int i = 0; i < SLOTS; i++) {
            const slot_t *s = &snap[i];
            if (!s->used || s->ok + s->fail == 0) continue;
            const uint8_t *m = s->mac;
            printf("TX %02x:%02x:%02x:%02x:%02x:%02x b=%lu p=%lu ok=%lu fail=%lu rssi=%ld\n", m[0], m[1], m[2], m[3],
                   m[4], m[5], (unsigned long)s->beacons, (unsigned long)s->probes, (unsigned long)s->ok,
                   (unsigned long)s->fail, (long)(s->ok ? s->rssi_sum / (int32_t)s->ok : 0));
        }
    }
}
