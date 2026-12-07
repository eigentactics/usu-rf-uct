/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* ESP-NOW pair A/B app (app-ab-03).
 *
 * Both boards run this image. The host drives them over the USB-Serial-JTAG console:
 *
 *   peer AA:BB:CC:DD:EE:FF open|enc   add (or modify) the other board as a peer, open or with an LMK
 *   run P uni|bc COUNT LEN INTERVAL   send COUNT pings of LEN bytes for phase P to the peer (uni) or to
 *                                     the broadcast address (bc). INTERVAL is ms between pings; 0 means
 *                                     burst: each ping waits for the previous one's send callback.
 *   stats                             print and clear what this board received as the echoing side
 *   hello                             reprint the ready line
 *   reinit                            esp_now_deinit, then init again (callbacks, PMK, broadcast peer); re-add
 *                                     the peer afterwards
 *
 * Every ping carries magic, phase, sequence number, phase count, the sender's timestamp and a CRC32
 * over the whole packet; the payload is a pattern derived from (phase, seq). A board that receives a
 * valid ping counts it (loss, duplicates, reorder, RSSI) and echoes it as a pong, unicast to the
 * source for a unicast ping, broadcast for a broadcast ping. The sender takes the RTT from each pong.
 *
 * Output lines (all start with a tag so the host can parse them):
 *   ENOW ready mac=.. ch=.. ver=..
 *   PEER mac=.. enc=0|1 rc=..
 *   TXDONE p= kind= n= len= sent= nomem= cb_ok= cb_fail= cb_timeout= ms=
 *   PONG p= got= dup= bad= late=
 *   RTT p= i= v,v,...       (us per seq in order, x for no pong)
 *   RX p= count= got= uniq= dup= reorder= rssi_sum= first_us= last_us=
 *   RXBAD n= ECHO ok= fail= nomem= qdrop=
 *   STATS end
 *   ENOWINIT rc=..          (esp_now_init's result at boot)
 *   REINIT deinit= init= recv_cb= send_cb= pmk= bcast=
 *   WAKE window_ms= interval_ms= rc_window= rc_interval=   (CONFIG_APP_ESPNOW_PS only)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "esp_wifi.h"
#include "esp_now.h"
#include "esp_event.h"
#include "esp_timer.h"
#include "esp_mac.h"
#include "nvs_flash.h"
#include "esp_rom_crc.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"

#define CHAN CONFIG_APP_ESPNOW_CHANNEL
#define MAXCOUNT 2000
#define PHASES 8
#define MAGIC 0x574f4e45u /* "ENOW" */
#define KIND_PING 1
#define KIND_PONG 2

typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint8_t kind, phase;
    uint16_t len;
    uint32_t seq, count;
    uint64_t t_us;
    uint32_t crc;
} hdr_t;

typedef struct {
    uint32_t count, got, uniq, dup, reorder, maxseq;
    int32_t rssi_sum;
    int64_t first_us, last_us;
    uint8_t seen[MAXCOUNT / 8];
} rxphase_t;

typedef struct {
    uint8_t dst[6];
    uint16_t len;
    uint8_t data[ESP_NOW_MAX_DATA_LEN_V2];
} echo_t;

static const uint8_t BCAST[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
static const uint8_t PMK[16] __attribute__((nonstring)) = "pmk-app-ab3-0001";
static const uint8_t LMK[16] __attribute__((nonstring)) = "lmk-app-ab3-0001";

static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static rxphase_t rxp[PHASES];
static uint32_t rx_bad, echo_ok, echo_fail, echo_nomem, echo_qdrop;
static QueueHandle_t echo_q;
static SemaphoreHandle_t sent_sem;
static volatile int sending; /* 1 while this board sends pings: send callbacks count as ping results */
static volatile uint32_t cb_ok, cb_fail;

static uint8_t peer_mac[6];
static int have_peer;
/* Sender side of the current phase. */
static volatile int tx_phase = -1;
static uint32_t rtt[MAXCOUNT];
static uint8_t pong_seen[MAXCOUNT / 8];
static volatile uint32_t pong_got, pong_dup, pong_bad, pong_late;

static uint32_t crc_of(uint8_t *buf, int len)
{
    hdr_t *h = (hdr_t *)buf;
    uint32_t saved = h->crc;
    h->crc = 0;
    uint32_t c = esp_rom_crc32_le(0, buf, len);
    h->crc = saved;
    return c;
}

static void fill(uint8_t *buf, int len, int phase, uint32_t seq, uint32_t count, uint8_t kind)
{
    hdr_t *h = (hdr_t *)buf;
    h->magic = MAGIC;
    h->kind = kind;
    h->phase = phase;
    h->len = len;
    h->seq = seq;
    h->count = count;
    h->t_us = esp_timer_get_time();
    for (int i = sizeof *h; i < len; i++) buf[i] = (uint8_t)(seq * 31u + i * 7u + phase);
    h->crc = crc_of(buf, len);
}

static int valid(const uint8_t *data, int len)
{
    if (len < (int)sizeof(hdr_t)) return 0;
    const hdr_t *h = (const hdr_t *)data;
    if (h->magic != MAGIC || h->len != len || h->phase >= PHASES || h->seq >= MAXCOUNT) return 0;
    if (crc_of((uint8_t *)data, len) != h->crc) return 0;
    for (int i = sizeof *h; i < len; i++)
        if (data[i] != (uint8_t)(h->seq * 31u + i * 7u + h->phase)) return 0;
    return 1;
}

static void recv_cb(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    int64_t now = esp_timer_get_time();
    if (!valid(data, len)) {
        portENTER_CRITICAL(&lock);
        rx_bad++;
        if (len >= (int)sizeof(hdr_t) && ((const hdr_t *)data)->kind == KIND_PONG) pong_bad++;
        portEXIT_CRITICAL(&lock);
        return;
    }
    const hdr_t *h = (const hdr_t *)data;
    if (h->kind == KIND_PONG) {
        portENTER_CRITICAL(&lock);
        if (h->phase != tx_phase) {
            pong_late++;
        } else if (pong_seen[h->seq / 8] & (1 << (h->seq % 8))) {
            pong_dup++;
        } else {
            pong_seen[h->seq / 8] |= 1 << (h->seq % 8);
            rtt[h->seq] = (uint32_t)(now - (int64_t)h->t_us);
            pong_got++;
        }
        portEXIT_CRITICAL(&lock);
        return;
    }
    if (h->kind != KIND_PING) return;
    portENTER_CRITICAL(&lock);
    rxphase_t *p = &rxp[h->phase];
    if (p->got == 0) p->first_us = now;
    p->last_us = now;
    p->count = h->count;
    p->got++;
    p->rssi_sum += info->rx_ctrl->rssi;
    if (p->seen[h->seq / 8] & (1 << (h->seq % 8))) {
        p->dup++;
    } else {
        p->seen[h->seq / 8] |= 1 << (h->seq % 8);
        p->uniq++;
        if (p->uniq > 1 && h->seq < p->maxseq) p->reorder++;
        if (h->seq > p->maxseq || p->uniq == 1) p->maxseq = h->seq;
    }
    portEXIT_CRITICAL(&lock);
    static echo_t e; /* recv callbacks are serialised in the Wi-Fi task */
    int bcast = memcmp(info->des_addr, BCAST, 6) == 0;
    memcpy(e.dst, bcast ? BCAST : info->src_addr, 6);
    e.len = len;
    memcpy(e.data, data, len);
    ((hdr_t *)e.data)->kind = KIND_PONG;
    ((hdr_t *)e.data)->crc = crc_of(e.data, len);
    if (xQueueSend(echo_q, &e, 0) != pdTRUE) {
        portENTER_CRITICAL(&lock);
        echo_qdrop++;
        portEXIT_CRITICAL(&lock);
    }
}

static void send_cb(const esp_now_send_info_t *tx_info, esp_now_send_status_t status)
{
    if (sending) {
        if (status == ESP_NOW_SEND_SUCCESS) cb_ok++; else cb_fail++;
        xSemaphoreGive(sent_sem);
    } else {
        portENTER_CRITICAL(&lock);
        if (status == ESP_NOW_SEND_SUCCESS) echo_ok++; else echo_fail++;
        portEXIT_CRITICAL(&lock);
    }
}

static void echo_task(void *arg)
{
    static echo_t e;
    for (;;) {
        if (xQueueReceive(echo_q, &e, portMAX_DELAY) != pdTRUE) continue;
        for (int tries = 0; tries < 20; tries++) {
            esp_err_t rc = esp_now_send(e.dst, e.data, e.len);
            if (rc != ESP_ERR_ESPNOW_NO_MEM) break;
            portENTER_CRITICAL(&lock);
            echo_nomem++;
            portEXIT_CRITICAL(&lock);
            vTaskDelay(1);
        }
    }
}

static int parse_mac(const char *s, uint8_t *mac)
{
    unsigned v[6];
    if (sscanf(s, "%x:%x:%x:%x:%x:%x", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5]) != 6) return 0;
    for (int i = 0; i < 6; i++) mac[i] = v[i];
    return 1;
}

static void cmd_peer(char *args)
{
    char mac_s[24], mode[8];
    if (sscanf(args, "%23s %7s", mac_s, mode) != 2 || !parse_mac(mac_s, peer_mac)) {
        printf("PEER? %s\n", args);
        return;
    }
    esp_now_peer_info_t p = {0};
    memcpy(p.peer_addr, peer_mac, 6);
    p.channel = 0;
    p.ifidx = WIFI_IF_STA;
    p.encrypt = strcmp(mode, "enc") == 0;
    if (p.encrypt) memcpy(p.lmk, LMK, 16);
    esp_err_t rc = esp_now_is_peer_exist(peer_mac) ? esp_now_mod_peer(&p) : esp_now_add_peer(&p);
    have_peer = rc == ESP_OK;
    esp_now_peer_num_t num;
    esp_now_get_peer_num(&num);
    printf("PEER mac=" MACSTR " enc=%d rc=0x%x total=%d encrypted=%d\n", MAC2STR(peer_mac), p.encrypt, rc,
           num.total_num, num.encrypt_num);
}

static void cmd_run(char *args)
{
    int phase, count, len, interval;
    char kind[4];
    if (sscanf(args, "%d %3s %d %d %d", &phase, kind, &count, &len, &interval) != 5 || phase < 0 ||
        phase >= PHASES || count < 1 || count > MAXCOUNT || len < (int)sizeof(hdr_t) ||
        len > ESP_NOW_MAX_DATA_LEN_V2 || interval < 0 || !have_peer) {
        printf("RUN? %s\n", args);
        return;
    }
    int bc = strcmp(kind, "bc") == 0;
    const uint8_t *dst = bc ? BCAST : peer_mac;
    static uint8_t buf[ESP_NOW_MAX_DATA_LEN_V2];
    portENTER_CRITICAL(&lock);
    memset(pong_seen, 0, sizeof pong_seen);
    memset(rtt, 0, sizeof rtt);
    pong_got = pong_dup = pong_bad = pong_late = 0;
    tx_phase = phase;
    portEXIT_CRITICAL(&lock);
    cb_ok = cb_fail = 0;
    xSemaphoreTake(sent_sem, 0);
    sending = 1;
    uint32_t sent = 0, nomem = 0, timeouts = 0;
    int64_t t0 = esp_timer_get_time();
    for (int seq = 0; seq < count; seq++) {
        if (interval) {
            int64_t due = t0 + (int64_t)seq * interval * 1000;
            int64_t wait = due - esp_timer_get_time();
            if (wait > 0) vTaskDelay(pdMS_TO_TICKS((wait + 999) / 1000));
        }
        fill(buf, len, phase, seq, count, KIND_PING);
        esp_err_t rc;
        while ((rc = esp_now_send(dst, buf, len)) == ESP_ERR_ESPNOW_NO_MEM) {
            nomem++;
            vTaskDelay(1);
        }
        if (rc == ESP_OK) {
            sent++;
            if (!interval && xSemaphoreTake(sent_sem, pdMS_TO_TICKS(200)) != pdTRUE) timeouts++;
        } else {
            printf("SENDERR seq=%d rc=0x%x\n", seq, rc);
        }
    }
    int64_t t1 = esp_timer_get_time();
    vTaskDelay(pdMS_TO_TICKS(300)); /* last send callbacks */
    sending = 0;
    printf("TXDONE p=%d kind=%s n=%d len=%d sent=%lu nomem=%lu cb_ok=%lu cb_fail=%lu cb_timeout=%lu ms=%lu\n",
           phase, bc ? "bc" : "uni", count, len, (unsigned long)sent, (unsigned long)nomem,
           (unsigned long)cb_ok, (unsigned long)cb_fail, (unsigned long)timeouts,
           (unsigned long)((t1 - t0) / 1000));
    vTaskDelay(pdMS_TO_TICKS(700)); /* late pongs */
    portENTER_CRITICAL(&lock);
    tx_phase = -1;
    portEXIT_CRITICAL(&lock);
    printf("PONG p=%d got=%lu dup=%lu bad=%lu late=%lu\n", phase, (unsigned long)pong_got,
           (unsigned long)pong_dup, (unsigned long)pong_bad, (unsigned long)pong_late);
    for (int i = 0; i < count; i += 50) {
        char line[600];
        int n = snprintf(line, sizeof line, "RTT p=%d i=%d ", phase, i);
        for (int j = i; j < count && j < i + 50; j++) {
            if (pong_seen[j / 8] & (1 << (j % 8)))
                n += snprintf(line + n, sizeof line - n, "%s%lu", j == i ? "" : ",", (unsigned long)rtt[j]);
            else
                n += snprintf(line + n, sizeof line - n, "%sx", j == i ? "" : ",");
        }
        printf("%s\n", line);
    }
}

static void cmd_stats(void)
{
    static rxphase_t snap[PHASES];
    uint32_t bad, ok, fail, nomem, qdrop;
    portENTER_CRITICAL(&lock);
    memcpy(snap, rxp, sizeof rxp);
    memset(rxp, 0, sizeof rxp);
    bad = rx_bad, ok = echo_ok, fail = echo_fail, nomem = echo_nomem, qdrop = echo_qdrop;
    rx_bad = echo_ok = echo_fail = echo_nomem = echo_qdrop = 0;
    portEXIT_CRITICAL(&lock);
    for (int i = 0; i < PHASES; i++) {
        rxphase_t *p = &snap[i];
        if (!p->got) continue;
        printf("RX p=%d count=%lu got=%lu uniq=%lu dup=%lu reorder=%lu rssi_sum=%ld first_us=%lld last_us=%lld\n", i,
               (unsigned long)p->count, (unsigned long)p->got, (unsigned long)p->uniq, (unsigned long)p->dup,
               (unsigned long)p->reorder, (long)p->rssi_sum, (long long)p->first_us, (long long)p->last_us);
    }
    printf("RXBAD n=%lu ECHO ok=%lu fail=%lu nomem=%lu qdrop=%lu\n", (unsigned long)bad, (unsigned long)ok,
           (unsigned long)fail, (unsigned long)nomem, (unsigned long)qdrop);
    printf("STATS end\n");
}

static void hello(void)
{
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    uint32_t ver = 0;
    esp_now_get_version(&ver);
    uint8_t primary;
    wifi_second_chan_t second;
    esp_wifi_get_channel(&primary, &second);
    printf("ENOW ready mac=" MACSTR " ch=%d ver=%lu\n", MAC2STR(mac), primary, (unsigned long)ver);
}

/* Connectionless power save (opt-in): the radio dozes between ESP-NOW wake windows. */
static void set_wake(void)
{
#if CONFIG_APP_ESPNOW_PS
    esp_err_t w = esp_now_set_wake_window(CONFIG_APP_ESPNOW_WAKE_WINDOW_MS);
    esp_err_t i = esp_wifi_connectionless_module_set_wake_interval(CONFIG_APP_ESPNOW_WAKE_INTERVAL_MS);
    printf("WAKE window_ms=%d interval_ms=%d rc_window=0x%x rc_interval=0x%x\n", CONFIG_APP_ESPNOW_WAKE_WINDOW_MS,
           CONFIG_APP_ESPNOW_WAKE_INTERVAL_MS, w, i);
#endif
}

/* reinit: esp_now_deinit, then the init sequence of app_main; the host re-adds its peer afterwards. */
static void cmd_reinit(void)
{
    esp_err_t d = esp_now_deinit();
    esp_err_t i = esp_now_init();
    esp_err_t r = esp_now_register_recv_cb(recv_cb);
    esp_err_t s = esp_now_register_send_cb(send_cb);
    esp_err_t k = esp_now_set_pmk(PMK);
    esp_now_peer_info_t b = {0};
    memcpy(b.peer_addr, BCAST, 6);
    b.ifidx = WIFI_IF_STA;
    esp_err_t p = esp_now_add_peer(&b);
    set_wake();
    printf("REINIT deinit=0x%x init=0x%x recv_cb=0x%x send_cb=0x%x pmk=0x%x bcast=0x%x\n", d, i, r, s, k, p);
}

static void console(void *arg)
{
    char line[96];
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
        if (strncmp(line, "peer ", 5) == 0) cmd_peer(line + 5);
        else if (strncmp(line, "run ", 4) == 0) cmd_run(line + 4);
        else if (strcmp(line, "stats") == 0) cmd_stats();
        else if (strcmp(line, "hello") == 0) hello();
        else if (strcmp(line, "reinit") == 0) cmd_reinit();
        else if (line[0]) printf("CMD? %s\n", line);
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
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());
#if CONFIG_APP_ESPNOW_PS
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_MIN_MODEM));
#else
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
#endif
    ESP_ERROR_CHECK(esp_wifi_set_channel(CHAN, WIFI_SECOND_CHAN_NONE));
    echo_q = xQueueCreate(8, sizeof(echo_t));
    sent_sem = xSemaphoreCreateBinary();
    esp_err_t rc = esp_now_init();
    printf("ENOWINIT rc=0x%x\n", rc);
    ESP_ERROR_CHECK(rc);
    ESP_ERROR_CHECK(esp_now_register_recv_cb(recv_cb));
    ESP_ERROR_CHECK(esp_now_register_send_cb(send_cb));
    ESP_ERROR_CHECK(esp_now_set_pmk(PMK));
    esp_now_peer_info_t b = {0};
    memcpy(b.peer_addr, BCAST, 6);
    b.ifidx = WIFI_IF_STA;
    ESP_ERROR_CHECK(esp_now_add_peer(&b));
    set_wake();
    xTaskCreate(echo_task, "echo", 3072, NULL, 6, NULL);
    xTaskCreate(console, "console", 4096, NULL, 5, NULL);
    hello();
}
