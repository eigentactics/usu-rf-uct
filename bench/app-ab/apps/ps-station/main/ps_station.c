/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* PS station: http-station plus the power_trace proxies (bench/power-trace), for power
 * tuning. Same HTTP endpoints; adds a configurable Wi-Fi power-save mode (none/min/max modem),
 * optional automatic light sleep (CONFIG_PM_ENABLE + tickless idle), and one "PWR" summary line
 * per CONFIG_APP_PWR_REPORT_MS.
 *
 * HTTP station: a small, ordinary ESP-IDF Wi-Fi application for retail/ours A/B runs.
 *
 * Joins CONFIG_APP_WIFI_SSID as a station (WPA2-PSK, or WPA3-SAE when the AP offers only SAE:
 * the threshold is WPA2 and SAE uses either PWE method), takes a DHCP lease and serves
 *   GET  /hello        a short text reply
 *   GET  /blob?kb=N    N KiB of blob_byte(offset), chunked
 *   POST /echo         the request body, unchanged
 *   GET  /stats        prints esp_wifi_statis_dump(WIFI_STATIS_ALL) on serial
 * With CONFIG_APP_SCAN_PERIOD_MS > 0 (the scan-heavy variant) a task also scans, alternating
 * active and passive all-channel scans, every period while it has an IP, and prints one
 * "APP scan" line per scan.
 * Serial lines starting "APP " are for the host script (bench/app-ab/run_ab.py).
 */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_event.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "esp_pm.h"
#include "power_trace.h"

#if CONFIG_PM_ENABLE && CONFIG_APP_LIGHT_SLEEP && CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#error "automatic light sleep drops the USB-Serial-JTAG console off the bus; use sdkconfig.lightsleep (UART console, no USB data)"
#endif

static volatile unsigned s_connects, s_disconnects, s_got_ip, s_hello, s_blob, s_echo;
static httpd_handle_t s_server;
static uint8_t s_buf[4096];

/* The host computes the same function; see run_ab.py. */
static inline uint8_t blob_byte(uint32_t i)
{
    return (uint8_t)((i * 31u) ^ (i >> 8) ^ (i >> 16));
}

static int rssi(void)
{
    int value = 0;
    return esp_wifi_sta_get_rssi(&value) == ESP_OK ? value : 0;
}

static esp_err_t hello_get(httpd_req_t *req)
{
    char reply[64];
    int length = snprintf(reply, sizeof reply, "hello from esp32c3 n=%u\n", ++s_hello);
    httpd_resp_set_type(req, "text/plain");
    return httpd_resp_send(req, reply, length);
}

static esp_err_t blob_get(httpd_req_t *req)
{
    char query[32], value[12];
    long kb = 1;
    if (httpd_req_get_url_query_str(req, query, sizeof query) == ESP_OK &&
        httpd_query_key_value(query, "kb", value, sizeof value) == ESP_OK) {
        kb = strtol(value, NULL, 10);
    }
    if (kb < 0 || kb > 65536) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "kb out of range");
    }
    s_blob++;
    httpd_resp_set_type(req, "application/octet-stream");
    uint32_t total = (uint32_t)kb * 1024u;
    for (uint32_t offset = 0; offset < total; offset += sizeof s_buf) {
        uint32_t n = total - offset < sizeof s_buf ? total - offset : sizeof s_buf;
        for (uint32_t i = 0; i < n; i++) {
            s_buf[i] = blob_byte(offset + i);
        }
        if (httpd_resp_send_chunk(req, (const char *)s_buf, n) != ESP_OK) {
            printf("APP blob aborted at %lu of %lu\n", (unsigned long)offset, (unsigned long)total);
            return ESP_FAIL;
        }
    }
    return httpd_resp_send_chunk(req, NULL, 0);
}

static esp_err_t echo_post(httpd_req_t *req)
{
    s_echo++;
    httpd_resp_set_type(req, "application/octet-stream");
    size_t remaining = req->content_len;
    while (remaining) {
        int n = httpd_req_recv(req, (char *)s_buf, remaining < sizeof s_buf ? remaining : sizeof s_buf);
        if (n == HTTPD_SOCK_ERR_TIMEOUT) {
            continue;
        }
        if (n <= 0) {
            printf("APP echo recv failed %d with %u left\n", n, (unsigned)remaining);
            return ESP_FAIL;
        }
        if (httpd_resp_send_chunk(req, (const char *)s_buf, n) != ESP_OK) {
            return ESP_FAIL;
        }
        remaining -= n;
    }
    return httpd_resp_send_chunk(req, NULL, 0);
}

/* Diagnostics: print the Wi-Fi stack's own counters (buffers, RX/TX, hardware) on serial. */
static esp_err_t stats_get(httpd_req_t *req)
{
    printf("APP stats begin\n");
    esp_err_t err = esp_wifi_statis_dump(WIFI_STATIS_ALL);
    printf("APP stats end err=%d\n", err);
    return httpd_resp_sendstr(req, err == ESP_OK ? "ok\n" : "error\n");
}

static void start_server(void)
{
    if (s_server) {
        return;
    }
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.lru_purge_enable = true;
    if (httpd_start(&s_server, &config) != ESP_OK) {
        printf("APP http start failed\n");
        return;
    }
    static const httpd_uri_t uris[] = {
        {.uri = "/hello", .method = HTTP_GET, .handler = hello_get},
        {.uri = "/blob", .method = HTTP_GET, .handler = blob_get},
        {.uri = "/echo", .method = HTTP_POST, .handler = echo_post},
        {.uri = "/stats", .method = HTTP_GET, .handler = stats_get},
    };
    for (size_t i = 0; i < sizeof uris / sizeof uris[0]; i++) {
        httpd_register_uri_handler(s_server, &uris[i]);
    }
    printf("APP http ready port=%d\n", config.server_port);
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
        const wifi_event_sta_connected_t *event = data;
        s_connects++;
        printf("APP connected bssid=" MACSTR " channel=%u authmode=%d rssi=%d connects=%u\n",
               MAC2STR(event->bssid), event->channel, event->authmode, rssi(), s_connects);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *event = data;
        s_disconnects++;
        printf("APP disconnected reason=%u rssi=%d disconnects=%u\n", event->reason, event->rssi, s_disconnects);
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        const ip_event_got_ip_t *event = data;
        s_got_ip++;
        printf("APP ip=" IPSTR " gw=" IPSTR " rssi=%d leases=%u uptime_ms=%lld\n", IP2STR(&event->ip_info.ip),
               IP2STR(&event->ip_info.gw), rssi(), s_got_ip, esp_timer_get_time() / 1000);
        start_server();
    }
}

#if CONFIG_APP_SCAN_PERIOD_MS > 0
static wifi_ap_record_t s_records[32];

static void scan_task(void *arg)
{
    for (unsigned n = 1;; n++) {
        vTaskDelay(pdMS_TO_TICKS(CONFIG_APP_SCAN_PERIOD_MS));
        while (s_got_ip == 0) {
            vTaskDelay(pdMS_TO_TICKS(500));
        }
        bool passive = (n & 1) == 0;
        wifi_scan_config_t scan = {.show_hidden = true,
                                   .scan_type = passive ? WIFI_SCAN_TYPE_PASSIVE : WIFI_SCAN_TYPE_ACTIVE};
        if (passive) {
            scan.scan_time.passive = 120;
        } else {
            scan.scan_time.active.min = 30;
            scan.scan_time.active.max = 60;
        }
        int64_t start = esp_timer_get_time();
        esp_err_t err = esp_wifi_scan_start(&scan, true);
        int64_t ms = (esp_timer_get_time() - start) / 1000;
        uint16_t total = 0, count = sizeof s_records / sizeof s_records[0];
        esp_wifi_scan_get_ap_num(&total);
        if (esp_wifi_scan_get_ap_records(&count, s_records) != ESP_OK) {
            count = 0;
        }
        int self = 0, self_rssi = 0, self_channel = 0;
        for (uint16_t i = 0; i < count; i++) {
            if (strcmp((const char *)s_records[i].ssid, CONFIG_APP_WIFI_SSID) == 0) {
                self++;
                self_rssi = s_records[i].rssi;
                self_channel = s_records[i].primary;
            }
        }
        printf("APP scan n=%u type=%s err=%d ms=%lld aps=%u self=%d self_rssi=%d self_channel=%d\n", n,
               passive ? "passive" : "active", err, ms, total, self, self_rssi, self_channel);
    }
}
#endif

#if CONFIG_APP_PWREV_DUMP_MS
static void pwrev_task(void *arg)
{
    (void)arg;
    TickType_t last = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&last, pdMS_TO_TICKS(CONFIG_APP_PWREV_DUMP_MS));
        power_trace_dump_events();
    }
}
#endif

void app_main(void)
{
    printf("APP boot ps-station\n");
    power_trace_tx_events(CONFIG_APP_PWR_TX_EVENTS);
    power_trace_start(CONFIG_APP_PWR_REPORT_MS);
#if CONFIG_APP_PWREV_DUMP_MS
    xTaskCreate(pwrev_task, "pwrev", 3072, NULL, 2, NULL);
#endif
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL, NULL));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL, NULL));
    wifi_config_t config = {
        .sta = {
            .ssid = CONFIG_APP_WIFI_SSID,
            .password = CONFIG_APP_WIFI_PASSWORD,
            .threshold.authmode = WIFI_AUTH_WPA2_PSK,
            .sae_pwe_h2e = WPA3_SAE_PWE_BOTH,
        },
    };
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &config));
    ESP_ERROR_CHECK(esp_wifi_start());
#if CONFIG_APP_WIFI_PS_NONE
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    printf("APP power save none\n");
#elif CONFIG_APP_WIFI_PS_MAX_MODEM
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_MAX_MODEM));
    printf("APP power save max_modem\n");
#else
    printf("APP power save min_modem\n");
#endif
#if CONFIG_PM_ENABLE
    esp_pm_config_t pm = { .max_freq_mhz = 160, .min_freq_mhz = 40, .light_sleep_enable = CONFIG_APP_LIGHT_SLEEP };
    ESP_ERROR_CHECK(esp_pm_configure(&pm));
    printf("APP pm max=160 min=40 light_sleep=%d\n", CONFIG_APP_LIGHT_SLEEP);
#endif
#if CONFIG_APP_SCAN_PERIOD_MS > 0
    xTaskCreate(scan_task, "app_scan", 4096, NULL, 4, NULL);
    printf("APP scan task period_ms=%d\n", CONFIG_APP_SCAN_PERIOD_MS);
#endif
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        wifi_ap_record_t ap;
        int8_t rssi_now = esp_wifi_sta_get_ap_info(&ap) == ESP_OK ? ap.rssi : 0;
        esp_netif_ip_info_t ip = {0};
        esp_netif_get_ip_info(esp_netif_get_handle_from_ifkey("WIFI_STA_DEF"), &ip);
        printf("APP status uptime_ms=%lld ip=" IPSTR " rssi=%d connects=%u disconnects=%u heap=%lu min_heap=%lu "
               "hello=%u blob=%u echo=%u\n", esp_timer_get_time() / 1000, IP2STR(&ip.ip), rssi_now, s_connects,
               s_disconnects,
               (unsigned long)esp_get_free_heap_size(), (unsigned long)esp_get_minimum_free_heap_size(),
               s_hello, s_blob, s_echo);
    }
}
