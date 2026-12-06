/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* HTTPS client: an ordinary ESP-IDF TLS (mbedTLS via esp-tls and esp_http_client) workload
 * for retail/ours A/B runs (round 5).
 *
 * Joins CONFIG_APP_WIFI_SSID, then fetches from tls_server.py on the rig host
 * (https://CONFIG_APP_HOST_IP:CONFIG_APP_TLS_PORT, certificate checked against the test CA):
 *   small      GET /blob?kb=1, a new TLS connection each (handshake cost)
 *   big        GET /blob?kb=256, a new connection each (throughput, board receiving)
 *   upload     POST /upload?kb=64, a new connection each (throughput, board sending); the
 *              server checks every byte and answers "ok n=N bad=B"
 *   keepalive  GET /blob?kb=16 on one kept-alive connection
 * Every received byte is checked against blob_byte(offset). One "APP tls" line per request:
 *   hs_ms  start to HTTP_EVENT_ON_CONNECTED (TCP connect + TLS handshake)
 *   ms     start to the last byte
 * then "APP tls done ok=N fail=M".
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "app_common.h"
#include "esp_http_client.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static int64_t s_connected_us;
static unsigned s_handshakes, s_ok, s_fail;
static uint8_t s_buf[4096];

static esp_err_t on_http(esp_http_client_event_t *event)
{
    if (event->event_id == HTTP_EVENT_ON_CONNECTED) {
        s_connected_us = esp_timer_get_time();
        s_handshakes++;
    }
    return ESP_OK;
}

static esp_http_client_handle_t client_for(const char *path, esp_http_client_method_t method, bool keepalive)
{
    char url[96];
    snprintf(url, sizeof url, "https://%s:%d%s", CONFIG_APP_HOST_IP, CONFIG_APP_TLS_PORT, path);
    esp_http_client_config_t config = {
        .url = url,
        .cert_pem = app_ca_pem,
        .method = method,
        .event_handler = on_http,
        .timeout_ms = 20000,
        .buffer_size = 2048,
        .buffer_size_tx = 1024,
        .keep_alive_enable = keepalive,
    };
    return esp_http_client_init(&config);
}

/* One GET on client (connecting if needed); every byte is checked. */
static void get_one(esp_http_client_handle_t client, const char *kind, int i, uint32_t kb)
{
    char path[32];
    snprintf(path, sizeof path, "/blob?kb=%" PRIu32, kb);
    char url[96];
    snprintf(url, sizeof url, "https://%s:%d%s", CONFIG_APP_HOST_IP, CONFIG_APP_TLS_PORT, path);
    esp_http_client_set_url(client, url);
    esp_http_client_set_method(client, HTTP_METHOD_GET);
    unsigned handshakes = s_handshakes;
    int64_t start = esp_timer_get_time();
    s_connected_us = 0;
    esp_err_t err = esp_http_client_open(client, 0);
    int64_t length = err == ESP_OK ? esp_http_client_fetch_headers(client) : -1;
    int64_t first_us = esp_timer_get_time();
    uint32_t total = 0, bad = 0;
    int status = err == ESP_OK ? esp_http_client_get_status_code(client) : 0;
    while (err == ESP_OK) {
        int n = esp_http_client_read(client, (char *)s_buf, sizeof s_buf);
        if (n < 0) {
            err = ESP_FAIL;
            break;
        }
        if (n == 0) {
            break;
        }
        for (int j = 0; j < n; j++) {
            bad += s_buf[j] != blob_byte(total + j);
        }
        total += n;
    }
    int64_t end = esp_timer_get_time();
    bool ok = err == ESP_OK && status == 200 && total == kb * 1024 && bad == 0 && length == (int64_t)kb * 1024;
    ok ? s_ok++ : s_fail++;
    long hs = s_handshakes != handshakes && s_connected_us ? (long)((s_connected_us - start) / 1000) : -1;
    printf("APP tls kind=%s i=%d ok=%d err=%d status=%d bytes=%" PRIu32 " bad=%" PRIu32 " hs_ms=%ld hdr_ms=%lld "
           "ms=%lld kib_s=%lld heap=%lu\n", kind, i, ok, err, status, total, bad, hs, (first_us - start) / 1000,
           (end - start) / 1000, end > start ? (int64_t)total * 1000000 / 1024 / (end - start) : 0,
           (unsigned long)esp_get_free_heap_size());
}

static void upload_one(int i, uint32_t kb)
{
    char path[32];
    snprintf(path, sizeof path, "/upload?kb=%" PRIu32, kb);
    esp_http_client_handle_t client = client_for(path, HTTP_METHOD_POST, false);
    esp_http_client_set_header(client, "Content-Type", "application/octet-stream");
    uint32_t total = kb * 1024;
    int64_t start = esp_timer_get_time();
    s_connected_us = 0;
    esp_err_t err = esp_http_client_open(client, total);
    uint32_t sent = 0;
    while (err == ESP_OK && sent < total) {
        uint32_t n = total - sent < sizeof s_buf ? total - sent : sizeof s_buf;
        for (uint32_t j = 0; j < n; j++) {
            s_buf[j] = blob_byte(sent + j);
        }
        int w = esp_http_client_write(client, (const char *)s_buf, n);
        if (w <= 0) {
            err = ESP_FAIL;
            break;
        }
        sent += w;
    }
    int64_t sent_us = esp_timer_get_time();
    char reply[64] = "";
    int status = 0;
    if (err == ESP_OK && esp_http_client_fetch_headers(client) >= 0) {
        status = esp_http_client_get_status_code(client);
        int n = esp_http_client_read_response(client, reply, sizeof reply - 1);
        reply[n > 0 ? n : 0] = 0;
    } else {
        err = ESP_FAIL;
    }
    int64_t end = esp_timer_get_time();
    char expect[64];
    snprintf(expect, sizeof expect, "ok n=%" PRIu32 " bad=0\n", total);
    bool ok = err == ESP_OK && status == 200 && strcmp(reply, expect) == 0;
    ok ? s_ok++ : s_fail++;
    reply[strcspn(reply, "\n")] = 0;
    printf("APP tls kind=upload i=%d ok=%d err=%d status=%d bytes=%" PRIu32 " reply=\"%s\" hs_ms=%ld send_ms=%lld "
           "ms=%lld kib_s=%lld heap=%lu\n", i, ok, err, status, sent, reply,
           s_connected_us ? (long)((s_connected_us - start) / 1000) : -1L, (sent_us - start) / 1000,
           (end - start) / 1000, end > start ? (int64_t)sent * 1000000 / 1024 / (end - start) : 0,
           (unsigned long)esp_get_free_heap_size());
    esp_http_client_cleanup(client);
}

static void status_extra(char *buf, size_t size)
{
    snprintf(buf, size, " tls_ok=%u tls_fail=%u handshakes=%u", s_ok, s_fail, s_handshakes);
}

void app_main(void)
{
    printf("APP boot https-client crc_check=%08" PRIx32 "\n", app_crc32("123456789", 9));
    app_wifi_init(false);
    app_wifi_start();
    app_status_start(5000, status_extra);
    app_wifi_wait_ip(-1);
    vTaskDelay(pdMS_TO_TICKS(1000));
    printf("APP tls start host=%s port=%d\n", CONFIG_APP_HOST_IP, CONFIG_APP_TLS_PORT);
    int64_t t0 = esp_timer_get_time();
    for (int i = 0; i < CONFIG_APP_TLS_SMALL; i++) {
        esp_http_client_handle_t client = client_for("/blob?kb=1", HTTP_METHOD_GET, false);
        get_one(client, "small", i, 1);
        esp_http_client_cleanup(client);
    }
    for (int i = 0; i < CONFIG_APP_TLS_BIG; i++) {
        esp_http_client_handle_t client = client_for("/blob?kb=256", HTTP_METHOD_GET, false);
        get_one(client, "big", i, 256);
        esp_http_client_cleanup(client);
    }
    for (int i = 0; i < CONFIG_APP_TLS_UPLOAD; i++) {
        upload_one(i, 64);
    }
    esp_http_client_handle_t client = client_for("/blob?kb=16", HTTP_METHOD_GET, true);
    unsigned before = s_handshakes;
    for (int i = 0; i < CONFIG_APP_TLS_KEEPALIVE; i++) {
        get_one(client, "keepalive", i, 16);
    }
    esp_http_client_cleanup(client);
    printf("APP tls done ok=%u fail=%u keepalive_handshakes=%u total_ms=%lld min_heap=%lu\n", s_ok, s_fail,
           s_handshakes - before, (esp_timer_get_time() - t0) / 1000, (unsigned long)esp_get_minimum_free_heap_size());
    for (;;) {
        vTaskDelay(portMAX_DELAY);
    }
}
