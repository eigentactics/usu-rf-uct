/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* HTTP SoftAP: the HTTP station app turned around, for retail/ours A/B runs of the AP side.
 *
 * The board is the access point: CONFIG_APP_SOFTAP_SSID on CONFIG_APP_SOFTAP_CHANNEL, WPA2-PSK
 * (PMF off) or WPA3-SAE (PMF required, either PWE method), with the default DHCP server on
 * 192.168.4.1. The host joins it as a station and serves the same load as the station app:
 *   GET  /hello        a short text reply
 *   GET  /blob?kb=N    N KiB of blob_byte(offset), chunked
 *   POST /echo         the request body, unchanged
 *   GET  /stats        prints esp_wifi_statis_dump(WIFI_STATIS_ALL) on serial
 *   GET  /delay?ms=N   "delayed N\n" after N ms: the reply reaches a host station that has
 *                      gone back to sleep, so it goes through the AP's power-save buffering
 * Serial lines starting "APP " are for the host script (bench/app-ab/run_ab.py --softap).
 */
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

#if CONFIG_APP_SOFTAP_SAE
#define APP_AUTHMODE WIFI_AUTH_WPA3_PSK
#else
#define APP_AUTHMODE WIFI_AUTH_WPA2_PSK
#endif

static volatile unsigned s_joins, s_leaves, s_leases, s_hello, s_blob, s_echo;
static httpd_handle_t s_server;
static uint8_t s_buf[4096];

/* The host computes the same function; see run_ab.py. */
static inline uint8_t blob_byte(uint32_t i)
{
    return (uint8_t)((i * 31u) ^ (i >> 8) ^ (i >> 16));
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

static esp_err_t delay_get(httpd_req_t *req)
{
    char query[32], value[12], reply[32];
    long ms = 0;
    if (httpd_req_get_url_query_str(req, query, sizeof query) == ESP_OK &&
        httpd_query_key_value(query, "ms", value, sizeof value) == ESP_OK) {
        ms = strtol(value, NULL, 10);
    }
    if (ms < 0 || ms > 10000) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "ms out of range");
    }
    vTaskDelay(pdMS_TO_TICKS(ms));
    int length = snprintf(reply, sizeof reply, "delayed %ld\n", ms);
    httpd_resp_set_type(req, "text/plain");
    return httpd_resp_send(req, reply, length);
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
        {.uri = "/delay", .method = HTTP_GET, .handler = delay_get},
    };
    for (size_t i = 0; i < sizeof uris / sizeof uris[0]; i++) {
        httpd_register_uri_handler(s_server, &uris[i]);
    }
    printf("APP http ready port=%d\n", config.server_port);
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_AP_START) {
        uint8_t mac[6];
        esp_wifi_get_mac(WIFI_IF_AP, mac);
        printf("APP softap ready bssid=" MACSTR " channel=%d authmode=%d uptime_ms=%lld\n", MAC2STR(mac),
               CONFIG_APP_SOFTAP_CHANNEL, APP_AUTHMODE,
               esp_timer_get_time() / 1000);
        start_server();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STOP) {
        printf("APP softap stopped\n");
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STACONNECTED) {
        const wifi_event_ap_staconnected_t *event = data;
        s_joins++;
        printf("APP sta joined mac=" MACSTR " aid=%u joins=%u\n", MAC2STR(event->mac), event->aid, s_joins);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STADISCONNECTED) {
        const wifi_event_ap_stadisconnected_t *event = data;
        s_leaves++;
        printf("APP sta left mac=" MACSTR " aid=%u reason=%u leaves=%u\n", MAC2STR(event->mac), event->aid,
               event->reason, s_leaves);
    } else if (base == IP_EVENT && id == IP_EVENT_ASSIGNED_IP_TO_CLIENT) {
        const ip_event_assigned_ip_to_client_t *event = data;
        s_leases++;
        printf("APP lease ip=" IPSTR " mac=" MACSTR " leases=%u\n", IP2STR(&event->ip), MAC2STR(event->mac),
               s_leases);
    }
}

void app_main(void)
{
    printf("APP boot http-softap\n");
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_ap();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL, NULL));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT, IP_EVENT_ASSIGNED_IP_TO_CLIENT, on_event, NULL,
                                                        NULL));
    wifi_config_t config = {
        .ap = {
            .ssid = CONFIG_APP_SOFTAP_SSID,
            .ssid_len = strlen(CONFIG_APP_SOFTAP_SSID),
            .password = CONFIG_APP_SOFTAP_PASSWORD,
            .channel = CONFIG_APP_SOFTAP_CHANNEL,
            .max_connection = 4,
            .authmode = APP_AUTHMODE,
#if CONFIG_APP_SOFTAP_SAE
            .pmf_cfg = {.capable = true, .required = true},
            .sae_pwe_h2e = WPA3_SAE_PWE_BOTH,
#else
            .pmf_cfg = {.capable = false, .required = false},
#endif
            .pairwise_cipher = WIFI_CIPHER_TYPE_CCMP,
        },
    };
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &config));
    ESP_ERROR_CHECK(esp_wifi_start());
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        wifi_sta_list_t stations = {0};
        esp_wifi_ap_get_sta_list(&stations);
        int rssi = stations.num ? stations.sta[0].rssi : 0;
        printf("APP status uptime_ms=%lld stations=%d rssi=%d joins=%u leaves=%u leases=%u heap=%lu min_heap=%lu "
               "hello=%u blob=%u echo=%u\n", esp_timer_get_time() / 1000, stations.num, rssi, s_joins, s_leaves,
               s_leases, (unsigned long)esp_get_free_heap_size(), (unsigned long)esp_get_minimum_free_heap_size(),
               s_hello, s_blob, s_echo);
    }
}
