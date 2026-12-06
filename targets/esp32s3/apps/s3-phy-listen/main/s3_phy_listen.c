/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Receive-only board-to-board listener for the S3 libphy A/B (targets/esp32s3/phy_ab/README.md).
 *
 * Wi-Fi mode NULL plus promiscuous receive (management, control, data, misc, FCS-failed). The
 * board never transmits: no scan, no connect, no injection. It hops across a channel list
 * (never 11), dwelling dwell_ms on each, and prints:
 *
 *   LISTEN ready macs=0:<mac>,1:<mac> channels=1,6 dwell_ms=1000
 *   F <ms> <idx> ch=<ch> rssi=<dBm> nf=<dBm> sig=<0 non-HT|1 HT> rate=<code> mcs=<n> cwb=<0|1> len=<n> fc=<hex>
 *       one line per intact frame (rx_state 0, sig_len >= 16) whose addr2 is a listed MAC
 *   W <seq> ch=<ch> ms=<dwell> all=<frames> fail=<FCS-failed> lost=<F records dropped>
 *   M <seq> <idx> n=<frames> rssi_mean=<x> rssi_min=<x> rssi_max=<x>   per listed MAC heard in the dwell
 *
 * Serial commands (one per line): "ch 1,6,9", "dwell N", "macs a,b", "status", and "peek N"
 * (diagnostic: P lines for the next N frames from any transmitter, FCS-failed included). Each echoes a
 * CONFIG line (or ERR). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"

#define MAXMACS 8
#define MAXCH 13
#define RING 512

typedef struct { uint32_t ms; uint8_t idx, ch, sig, rate, mcs, cwb, fc, state; int8_t rssi, nf; uint16_t len; uint8_t a2[6]; } rec_t;
typedef struct { uint32_t n; int32_t sum; int8_t mn, mx; } macstat_t;

static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static uint8_t macs[MAXMACS][6];
static int nmacs;
static uint8_t chans[MAXCH];
static int nchans;
static volatile int dwell_ms = CONFIG_APP_LISTEN_DWELL_MS;
static volatile uint8_t cur_ch;
static rec_t ring[RING];
static uint32_t head, tail, lost;
static uint32_t win_all, win_fail;
static macstat_t ms[MAXMACS];
static volatile int peek; /* "peek N": also print the next N frames from any transmitter */

static void push(const wifi_promiscuous_pkt_t *p, const uint8_t *h, uint8_t idx)
{
    if (head - tail >= RING) {
        lost++;
        return;
    }
    rec_t *e = &ring[head % RING];
    e->ms = (uint32_t)(esp_timer_get_time() / 1000);
    e->idx = idx; e->ch = cur_ch; e->sig = p->rx_ctrl.sig_mode; e->rate = p->rx_ctrl.rate;
    e->mcs = p->rx_ctrl.mcs; e->cwb = p->rx_ctrl.cwb; e->fc = h[0]; e->rssi = p->rx_ctrl.rssi;
    e->nf = p->rx_ctrl.noise_floor; e->len = p->rx_ctrl.sig_len; e->state = p->rx_ctrl.rx_state;
    memcpy(e->a2, p->rx_ctrl.sig_len >= 16 ? h + 10 : (const uint8_t *)"\0\0\0\0\0\0", 6);
    head++;
}

static void rx(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *p = buf;
    const uint8_t *h = p->payload;
    portENTER_CRITICAL_ISR(&lock);
    win_all++;
    if (peek > 0) {
        peek--;
        push(p, h, 255);
    }
    if (p->rx_ctrl.rx_state != 0) {
        win_fail++;
    } else if (p->rx_ctrl.sig_len >= 16) {
        for (int i = 0; i < nmacs; i++) {
            if (memcmp(h + 10, macs[i], 6) != 0) continue;
            int8_t r = p->rx_ctrl.rssi;
            macstat_t *s = &ms[i];
            if (!s->n || r < s->mn) s->mn = r;
            if (!s->n || r > s->mx) s->mx = r;
            s->n++;
            s->sum += r;
            push(p, h, i);
            break;
        }
    }
    portEXIT_CRITICAL_ISR(&lock);
}

/* "1,6,9" -> channel list. Rejects 11 and anything outside 1..13. Returns count or -1. */
static int parse_channels(const char *s, uint8_t *out)
{
    int n = 0;
    while (*s) {
        while (*s == ' ' || *s == ',') s++;
        if (!*s) break;
        char *end;
        long c = strtol(s, &end, 10);
        if (end == s || c < 1 || c > 13 || c == 11 || n >= MAXCH) {
            printf("ERR channel list rejected at '%s' (1-13, never 11)\n", s);
            return -1;
        }
        out[n++] = (uint8_t)c;
        s = end;
    }
    return n ? n : -1;
}

static int parse_macs(const char *s, uint8_t out[][6])
{
    int n = 0;
    while (*s) {
        while (*s == ' ' || *s == ',') s++;
        if (!*s) break;
        unsigned b[6];
        int used = 0;
        if (n >= MAXMACS || sscanf(s, "%2x:%2x:%2x:%2x:%2x:%2x%n", &b[0], &b[1], &b[2], &b[3], &b[4], &b[5], &used) != 6) {
            printf("ERR mac list rejected at '%s'\n", s);
            return -1;
        }
        for (int i = 0; i < 6; i++) out[n][i] = b[i];
        n++;
        s += used;
    }
    return n;
}

static void print_config(const char *tag)
{
    printf("%s macs=", tag);
    for (int i = 0; i < nmacs; i++)
        printf("%s%d:%02x:%02x:%02x:%02x:%02x:%02x", i ? "," : "", i, macs[i][0], macs[i][1], macs[i][2], macs[i][3],
               macs[i][4], macs[i][5]);
    printf(" channels=");
    for (int i = 0; i < nchans; i++) printf("%s%d", i ? "," : "", chans[i]);
    printf(" dwell_ms=%d receive-only\n", dwell_ms);
}

static void command(char *line)
{
    while (*line && isspace((unsigned char)*line)) line++;
    if (!strncmp(line, "ch ", 3)) {
        uint8_t c[MAXCH];
        int n = parse_channels(line + 3, c);
        if (n > 0) {
            portENTER_CRITICAL(&lock);
            memcpy(chans, c, n);
            nchans = n;
            portEXIT_CRITICAL(&lock);
        }
    } else if (!strncmp(line, "dwell ", 6)) {
        int v = atoi(line + 6);
        if (v >= 100 && v <= 600000) dwell_ms = v;
        else printf("ERR dwell %d out of range 100..600000\n", v);
    } else if (!strncmp(line, "macs ", 5)) {
        uint8_t m[MAXMACS][6];
        int n = parse_macs(line + 5, m);
        if (n >= 0) {
            portENTER_CRITICAL(&lock);
            memcpy(macs, m, sizeof m);
            nmacs = n;
            memset(ms, 0, sizeof ms);
            portEXIT_CRITICAL(&lock);
        }
    } else if (!strncmp(line, "peek ", 5)) {
        peek = atoi(line + 5);
        return;
    } else if (strncmp(line, "status", 6) && *line) {
        printf("ERR unknown command '%s'\n", line);
        return;
    }
    print_config("CONFIG");
}

static void input_task(void *arg)
{
    char line[160];
    size_t k = 0;
    for (;;) {
        int c = getchar();
        if (c == EOF) { vTaskDelay(pdMS_TO_TICKS(20) ? pdMS_TO_TICKS(20) : 1); continue; }
        if (c == '\r' || c == '\n') {
            line[k] = 0;
            if (k) command(line);
            k = 0;
        } else if (k < sizeof line - 1) {
            line[k++] = (char)c;
        }
    }
}

static void print_task(void *arg)
{
    for (;;) {
        rec_t e;
        bool have = false;
        portENTER_CRITICAL(&lock);
        if (tail != head) { e = ring[tail % RING]; tail++; have = true; }
        portEXIT_CRITICAL(&lock);
        if (!have) { vTaskDelay(1); continue; }  /* >= 1 tick: pdMS_TO_TICKS(5) is 0 at 100 Hz */
        if (e.idx == 255) {
            printf("P %lu ch=%u rssi=%d state=%u len=%u fc=%02x a2=%02x:%02x:%02x:%02x:%02x:%02x\n", (unsigned long)e.ms,
                   e.ch, e.rssi, e.state, e.len, e.fc, e.a2[0], e.a2[1], e.a2[2], e.a2[3], e.a2[4], e.a2[5]);
            continue;
        }
        printf("F %lu %u ch=%u rssi=%d nf=%d sig=%u rate=%u mcs=%u cwb=%u len=%u fc=%02x\n", (unsigned long)e.ms, e.idx,
               e.ch, e.rssi, e.nf, e.sig, e.rate, e.mcs, e.cwb, e.len, e.fc);
    }
}

void app_main(void)
{
    usb_serial_jtag_driver_config_t usj = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&usj);
    usb_serial_jtag_vfs_use_driver();
    setvbuf(stdout, NULL, _IOLBF, 0);
    setvbuf(stdin, NULL, _IONBF, 0);
    nmacs = parse_macs(CONFIG_APP_LISTEN_MACS, macs);
    if (nmacs < 0) nmacs = 0;
    nchans = parse_channels(CONFIG_APP_LISTEN_CHANNELS, chans);
    if (nchans <= 0) { chans[0] = 1; nchans = 1; }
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
    cur_ch = chans[0];
    ESP_ERROR_CHECK(esp_wifi_set_channel(cur_ch, WIFI_SECOND_CHAN_NONE));
    print_config("LISTEN ready");
    xTaskCreate(print_task, "fprint", 4096, NULL, 3, NULL);
    xTaskCreate(input_task, "input", 4096, NULL, 4, NULL);
    macstat_t snap[MAXMACS];
    for (uint32_t seq = 1, pos = 0;; seq++) {
        int64_t t0 = esp_timer_get_time();
        vTaskDelay(pdMS_TO_TICKS(dwell_ms));
        portENTER_CRITICAL(&lock);
        int64_t t1 = esp_timer_get_time();
        uint32_t all = win_all, fail = win_fail, lst = lost;
        uint8_t ch = cur_ch;
        int nm = nmacs;
        memcpy(snap, ms, sizeof ms);
        memset(ms, 0, sizeof ms);
        win_all = win_fail = lost = 0;
        pos = (pos + 1) % (nchans ? nchans : 1);
        uint8_t next = chans[pos < nchans ? pos : 0];
        portEXIT_CRITICAL(&lock);
        printf("W %lu ch=%u ms=%lu all=%lu fail=%lu lost=%lu\n", (unsigned long)seq, ch, (unsigned long)((t1 - t0) / 1000),
               (unsigned long)all, (unsigned long)fail, (unsigned long)lst);
        for (int i = 0; i < nm; i++)
            if (snap[i].n)
                printf("M %lu %d n=%lu rssi_mean=%.1f rssi_min=%d rssi_max=%d\n", (unsigned long)seq, i,
                       (unsigned long)snap[i].n, (double)snap[i].sum / snap[i].n, snap[i].mn, snap[i].mx);
        if (next != ch) {
            /* Records queued before the switch keep the channel they were heard on. */
            esp_wifi_set_channel(next, WIFI_SECOND_CHAN_NONE);
            cur_ch = next;
        }
    }
}
