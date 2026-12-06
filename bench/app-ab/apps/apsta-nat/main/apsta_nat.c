/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* AP+STA NAT: an ordinary ESP-IDF AP+STA router for retail/ours A/B runs (round 5).
 *
 * WIFI_MODE_APSTA: the station joins CONFIG_APP_WIFI_SSID (the rig AP, DHCP from the host);
 * the SoftAP CONFIG_APP_SOFTAP_SSID (WPA2-PSK, CONFIG_APP_SOFTAP_CHANNEL, 192.168.4.1/24 with
 * a DHCP server) takes a client, and lwIP NAPT on the AP interface forwards the client's
 * traffic out through the station. The board also serves, on both interfaces,
 *   GET /hello, GET /blob?kb=N (blob_byte pattern), POST /echo
 * so the host can load the board itself while it forwards. Serial lines as in http-station
 * and http-softap ("APP ip=", "APP softap ready", "APP sta joined", "APP http ready").
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app_common.h"
#include "esp_event.h"
#include "esp_http_server.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/stats.h"

static volatile unsigned s_hello, s_blob, s_echo;
static httpd_handle_t s_server;
static uint8_t s_buf[4096];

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
        if (n <= 0 || httpd_resp_send_chunk(req, (const char *)s_buf, n) != ESP_OK) {
            return ESP_FAIL;
        }
        remaining -= n;
    }
    return httpd_resp_send_chunk(req, NULL, 0);
}

static void start_server(void)
{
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
    };
    for (size_t i = 0; i < sizeof uris / sizeof uris[0]; i++) {
        httpd_register_uri_handler(s_server, &uris[i]);
    }
    printf("APP http ready port=%d\n", config.server_port);
}

static void status_extra(char *buf, size_t size)
{
    wifi_sta_list_t list = {0};
    esp_wifi_ap_get_sta_list(&list);
    snprintf(buf, size, " ap_stations=%d hello=%u blob=%u echo=%u ip_fw=%lu ip_drop=%lu", list.num, s_hello, s_blob,
             s_echo,
#if IP_STATS
             (unsigned long)lwip_stats.ip.fw, (unsigned long)lwip_stats.ip.drop
#else
             0UL, 0UL
#endif
    );
}

#if CONFIG_APP_APSTA_STATS
/* Diagnostic: the Wi-Fi stack's own counters (esp_wifi_statis_dump) once the station has had
 * three authentication timeouts in a row, and once after it gets its IP, for comparison. */
static void on_auth_fail(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    static int expired, dumped;
    const wifi_event_sta_disconnected_t *event = data;
    expired = event->reason == WIFI_REASON_AUTH_EXPIRE ? expired + 1 : 0;
    if (expired == 3 && !dumped) {
        dumped = 1;
        printf("APP stats begin when=auth_fail\n");
        printf("APP stats end err=%d\n", esp_wifi_statis_dump(WIFI_STATIS_ALL));
    }
}
#endif

void app_main(void)
{
    printf("APP boot apsta-nat\n");
    app_wifi_init(true);
    wifi_config_t ap = {
        .ap = {
            .ssid = CONFIG_APP_SOFTAP_SSID,
            .ssid_len = strlen(CONFIG_APP_SOFTAP_SSID),
            .password = CONFIG_APP_SOFTAP_PASSWORD,
            .channel = CONFIG_APP_SOFTAP_CHANNEL,
            .authmode = WIFI_AUTH_WPA2_PSK,
            .pairwise_cipher = WIFI_CIPHER_TYPE_CCMP,
            .max_connection = 2,
            .pmf_cfg = {.required = false},
        },
    };
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap));
    app_wifi_start();
    app_status_start(5000, status_extra);
    start_server();
#if CONFIG_APP_APSTA_STATS
    esp_event_handler_instance_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_auth_fail, NULL, NULL);
#endif
    app_wifi_wait_ip(-1);
    esp_err_t err = esp_netif_napt_enable(app_ap_netif());
    printf("APP napt enable err=%d\n", err);
#if CONFIG_APP_APSTA_STATS
    printf("APP stats begin when=ip\n");
    printf("APP stats end err=%d\n", esp_wifi_statis_dump(WIFI_STATIS_ALL));
#endif
}
