/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Coex station: http-station (bench/app-ab/apps/http-station) with BLE running beside it on
 * the same board, for retail/ours A/B runs of Wi-Fi/BLE coexistence (libcoexist arbitration).
 *
 * Joins CONFIG_APP_WIFI_SSID as a station and serves the http-station endpoints
 *   GET  /hello, GET /blob?kb=N, POST /echo, GET /stats
 * while ble_load.c advertises (CONFIG_APP_BLE_ADV, connectable, 100 ms) or scans
 * (CONFIG_APP_BLE_SCAN, 50% duty), and prints the board's own BLE counters as "APP ble" lines.
 * Serial lines starting "APP " are for the host script (bench/app-ab/run_ab.py).
 *
 * CONFIG_APP_PHY_HOOKS (PHY A/B, targets/esp32s3/phy_ab/README.md) adds, without changing anything
 * else: HT20 on the station, boot timing marks (reset to Wi-Fi start, connect and IP, on the
 * board's own clock), the RF calibration result as stored in NVS, a per-boot calibration mode, and
 *   GET /phy                 JSON: reset reason, boot marks, calibration, TX power, channel, RSSI
 *   GET /phy?next=full|partial   the calibration mode of the following boots (kept in NVS)
 *   GET /phycal              the stored calibration of this boot (esp_phy_calibration_data_t, 1904 bytes)
 *   GET /txpower[?dbm=N]     set the maximum TX power (2..10 dBm), reply with the read-back
 *   GET /reboot              esp_restart() after the reply
 *
 * Coex reach options (evidence/c3-snowball-03; all off by default, and the paired retail image is
 * built with the same ones):
 *   CONFIG_APP_COEX_API      the public coexistence API once the IP is up ("APP coex ..." lines)
 *   CONFIG_APP_COEX_TEARDOWN GET /teardown: BLE host and controller down, then Wi-Fi stop and deinit
 *   CONFIG_APP_EXT_COEX      external coexistence (3-wire leader) with BT off
 */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_coexist.h"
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
#if CONFIG_APP_PHY_HOOKS
#include "esp_phy_init.h"
#include "esp_rom_crc.h"
#include "nvs.h"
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

#if CONFIG_APP_PHY_HOOKS
/* Boot marks in microseconds of esp_timer (the system timer, which runs from the chip reset). */
static int64_t s_t_main, s_t_init0, s_t_init1, s_t_start0, s_t_start1, s_t_sta_start, s_t_conn, s_t_ip;
static int s_reset_reason, s_cal_mode_full, s_cal_loaded;
static uint32_t s_cal_crc;
static esp_phy_calibration_data_t s_cal;
static int s_cal_erase_err;

/* The calibration mode of this boot: "full" (default) erases the stored calibration first, so
 * esp_phy_load_cal_and_init falls back to a full calibration and stores its result; "partial"
 * keeps the stored data, so the PHY runs the configured (partial) calibration from it. The mode
 * stays until the host changes it (/phy?next=...), so an extra reset (a USB port reopen) boots
 * the same way. */
static void phy_cal_mode_for_boot(void)
{
    nvs_handle_t h;
    uint8_t next = 0;
    if (nvs_open("phyab", NVS_READONLY, &h) == ESP_OK) {
        nvs_get_u8(h, "next", &next);
        nvs_close(h);
    }
    s_cal_mode_full = next == 0;
    s_cal_erase_err = s_cal_mode_full ? esp_phy_erase_cal_data_in_nvs() : 0;
}

static void phy_cal_report(void)
{
    s_cal_loaded = esp_phy_load_cal_data_from_nvs(&s_cal) == ESP_OK;
    s_cal_crc = s_cal_loaded ? esp_rom_crc32_le(0, (const uint8_t *)&s_cal, sizeof s_cal) : 0;
    /* The full blob is served by GET /phycal: a line this long loses bytes on the USB console
     * while the host reopens the port after a reset. */
    printf("APP phycal mode=%s erase_err=%d loaded=%d crc=%08lx len=%u version=%02x%02x%02x%02x\n",
           s_cal_mode_full ? "full" : "partial", s_cal_erase_err, s_cal_loaded, (unsigned long)s_cal_crc,
           (unsigned)sizeof s_cal, s_cal.version[0], s_cal.version[1], s_cal.version[2], s_cal.version[3]);
}

static esp_err_t phycal_get(httpd_req_t *req)
{
    if (!s_cal_loaded) {
        return httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "no stored calibration");
    }
    httpd_resp_set_type(req, "application/octet-stream");
    return httpd_resp_send(req, (const char *)&s_cal, sizeof s_cal);
}

static int phy_json(char *out, size_t size)
{
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    uint8_t primary = 0;
    wifi_second_chan_t second = 0;
    esp_wifi_get_channel(&primary, &second);
    wifi_bandwidth_t bw = 0;
    esp_wifi_get_bandwidth(WIFI_IF_STA, &bw);
#define MS(t) ((t) ? (long long)((t) / 1000) : -1LL)
    return snprintf(out, size,
                    "{\"reset_reason\":%d,\"t_main_ms\":%lld,\"t_wifi_init_ms\":%lld,\"t_wifi_init_done_ms\":%lld,"
                    "\"t_wifi_start_ms\":%lld,\"t_wifi_start_done_ms\":%lld,\"t_sta_start_ms\":%lld,"
                    "\"t_connected_ms\":%lld,\"t_ip_ms\":%lld,\"wifi_start_us\":%lld,\"cal_mode\":\"%s\","
                    "\"cal_loaded\":%d,\"cal_crc\":\"%08lx\",\"tx_power_qdbm\":%d,\"channel\":%u,\"second\":%d,"
                    "\"bandwidth\":%d,\"rssi\":%d,\"connects\":%u,\"disconnects\":%u,\"uptime_ms\":%lld}\n",
                    s_reset_reason, MS(s_t_main), MS(s_t_init0), MS(s_t_init1), MS(s_t_start0), MS(s_t_start1),
                    MS(s_t_sta_start), MS(s_t_conn), MS(s_t_ip), (long long)(s_t_start1 - s_t_start0),
                    s_cal_mode_full ? "full" : "partial", s_cal_loaded, (unsigned long)s_cal_crc, power, primary,
                    (int)second, (int)bw, rssi(), s_connects, s_disconnects, esp_timer_get_time() / 1000);
#undef MS
}

static esp_err_t phy_get(httpd_req_t *req)
{
    char query[32], value[12], reply[640];
    if (httpd_req_get_url_query_str(req, query, sizeof query) == ESP_OK &&
        httpd_query_key_value(query, "next", value, sizeof value) == ESP_OK) {
        int partial = strcmp(value, "partial") == 0;
        if (!partial && strcmp(value, "full") != 0) {
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "next=full|partial");
        }
        nvs_handle_t h;
        esp_err_t err = nvs_open("phyab", NVS_READWRITE, &h);
        if (err == ESP_OK) {
            err = nvs_set_u8(h, "next", partial);
            if (err == ESP_OK) {
                err = nvs_commit(h);
            }
            nvs_close(h);
        }
        if (err != ESP_OK) {
            return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "nvs");
        }
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, reply, phy_json(reply, sizeof reply));
}

static esp_err_t txpower_get(httpd_req_t *req)
{
    char query[32], value[12], reply[96];
    if (httpd_req_get_url_query_str(req, query, sizeof query) == ESP_OK &&
        httpd_query_key_value(query, "dbm", value, sizeof value) == ESP_OK) {
        long dbm = strtol(value, NULL, 10);
        if (dbm < 2 || dbm > 10) {     /* the rig boards' cap is 10 dBm */
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "dbm 2..10");
        }
        esp_err_t err = esp_wifi_set_max_tx_power((int8_t)(dbm * 4));
        printf("APP txpower set dbm=%ld err=%d\n", dbm, err);
    }
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    int length = snprintf(reply, sizeof reply, "{\"tx_power_qdbm\":%d,\"rssi\":%d}\n", power, rssi());
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, reply, length);
}

static void restart_later(void *arg)
{
    vTaskDelay(pdMS_TO_TICKS(300));
    esp_restart();
}

static esp_err_t reboot_get(httpd_req_t *req)
{
    httpd_resp_sendstr(req, "rebooting\n");
    xTaskCreate(restart_later, "reboot", 2048, NULL, 5, NULL);
    return ESP_OK;
}
#endif

#if CONFIG_APP_COEX_API
/* Preference and status bits as an application uses them: esp_coex_preference_set is deprecated
 * but still public; the BLE mesh status bits are the ones ESP-BLE-MESH sets while it provisions
 * and while it carries traffic. */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wdeprecated-declarations"
static void coex_api_task(void *arg)
{
    vTaskDelay(pdMS_TO_TICKS(1000));
    static const esp_coex_prefer_t prefer[] = {ESP_COEX_PREFER_WIFI, ESP_COEX_PREFER_BT, ESP_COEX_PREFER_BALANCE};
    int errors = 0;
    for (size_t i = 0; i < sizeof prefer / sizeof prefer[0]; i++) {
        esp_err_t err = esp_coex_preference_set(prefer[i]);
        printf("APP coex preference=%d err=%d\n", (int)prefer[i], err);
        errors += err != ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
#if CONFIG_BT_ENABLED
    static const struct {
        bool set;
        uint32_t bit;
    } steps[] = {
        {true, ESP_COEX_BLE_ST_MESH_CONFIG}, {false, ESP_COEX_BLE_ST_MESH_CONFIG},
        {true, ESP_COEX_BLE_ST_MESH_TRAFFIC}, {false, ESP_COEX_BLE_ST_MESH_TRAFFIC},
    };
    for (size_t i = 0; i < sizeof steps / sizeof steps[0]; i++) {
        esp_err_t err = steps[i].set ? esp_coex_status_bit_set(ESP_COEX_ST_TYPE_BLE, steps[i].bit)
                                     : esp_coex_status_bit_clear(ESP_COEX_ST_TYPE_BLE, steps[i].bit);
        printf("APP coex status %s ble 0x%02lx err=%d\n", steps[i].set ? "set" : "clear", (unsigned long)steps[i].bit, err);
        errors += err != ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
#endif
#if CONFIG_APP_COEX_SCAN
    /* Passive (no probe requests), channels 1-6 only (never 11), for the test AP's SSID only (the driver
     * drops every other network's records), returning to the home channel between channels beside
     * BLE (coex_background_scan): the coexistence time-slice path at each return. */
    uint8_t home = 0;
    wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
    esp_wifi_get_channel(&home, &second);
    wifi_scan_config_t scan = {
        .ssid = (uint8_t *)CONFIG_APP_WIFI_SSID,
        .channel = 0,
        .scan_type = WIFI_SCAN_TYPE_PASSIVE,
        .scan_time.passive = 120,
        .channel_bitmap.ghz_2_channels = 0x7E, /* bits 1-6: channels 1-6 */
        .coex_background_scan = true,
    };
    esp_err_t scan_err = esp_wifi_scan_start(&scan, true);
    uint16_t found = 0;
    esp_wifi_scan_get_ap_num(&found);
    printf("APP coex scan passive ch1-6 home_channel_ok=%d err=%d own_ssid_found=%d\n", home == 6, scan_err, found > 0);
    errors += scan_err != ESP_OK || found == 0;
    esp_wifi_clear_ap_list();
#endif
    printf("APP coex api done errors=%d\n", errors);
    vTaskDelete(NULL);
}
#pragma GCC diagnostic pop
#endif

#if CONFIG_APP_EXT_COEX
static void ext_coex_start(void)
{
    esp_external_coex_gpio_set_t pins = {
        .request = CONFIG_APP_EXT_COEX_REQUEST_GPIO,
        .priority = CONFIG_APP_EXT_COEX_PRIORITY_GPIO,
        .grant = CONFIG_APP_EXT_COEX_GRANT_GPIO,
    };
    esp_err_t err = esp_enable_extern_coex_gpio_pin(EXTERN_COEX_WIRE_3, pins);
    printf("APP extcoex enable wire=3 request=%d priority=%d grant=%d err=%d\n", CONFIG_APP_EXT_COEX_REQUEST_GPIO,
           CONFIG_APP_EXT_COEX_PRIORITY_GPIO, CONFIG_APP_EXT_COEX_GRANT_GPIO, err);
}
#endif

#if CONFIG_APP_COEX_TEARDOWN
int ble_load_stop(void);
static volatile bool s_teardown;

static void teardown_task(void *arg)
{
    vTaskDelay(pdMS_TO_TICKS(300));
    int errors = ble_load_stop();
#if CONFIG_APP_EXT_COEX
    esp_err_t ext = esp_disable_extern_coex_gpio_pin();
    printf("APP teardown extcoex disable err=%d\n", ext);
    errors += ext != ESP_OK;
#endif
    esp_err_t err = esp_wifi_stop();
    printf("APP teardown wifi stop err=%d\n", err);
    errors += err != ESP_OK;
    err = esp_wifi_deinit();
    printf("APP teardown wifi deinit err=%d\n", err);
    errors += err != ESP_OK;
    printf("APP teardown done errors=%d\n", errors);
    /* A later line for the host to wait on, so periodic reports (a trace dump) cover the teardown. */
    vTaskDelay(pdMS_TO_TICKS(3000));
    printf("APP teardown settled\n");
    vTaskDelete(NULL);
}

static esp_err_t teardown_get(httpd_req_t *req)
{
    if (s_teardown) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "teardown already requested");
    }
    s_teardown = true;
    httpd_resp_sendstr(req, "teardown\n");
    xTaskCreate(teardown_task, "teardown", 4096, NULL, 5, NULL);
    return ESP_OK;
}
#endif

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
#if CONFIG_APP_PHY_HOOKS
        {.uri = "/phy", .method = HTTP_GET, .handler = phy_get},
        {.uri = "/txpower", .method = HTTP_GET, .handler = txpower_get},
        {.uri = "/phycal", .method = HTTP_GET, .handler = phycal_get},
        {.uri = "/reboot", .method = HTTP_GET, .handler = reboot_get},
#endif
#if CONFIG_APP_COEX_TEARDOWN
        {.uri = "/teardown", .method = HTTP_GET, .handler = teardown_get},
#endif
    };
    for (size_t i = 0; i < sizeof uris / sizeof uris[0]; i++) {
        httpd_register_uri_handler(s_server, &uris[i]);
    }
    printf("APP http ready port=%d\n", config.server_port);
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
#if CONFIG_APP_PHY_HOOKS
        s_t_sta_start = esp_timer_get_time();
#endif
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
        const wifi_event_sta_connected_t *event = data;
        s_connects++;
#if CONFIG_APP_PHY_HOOKS
        if (!s_t_conn) {
            s_t_conn = esp_timer_get_time();
        }
#endif
        printf("APP connected bssid=" MACSTR " channel=%u authmode=%d rssi=%d connects=%u\n",
               MAC2STR(event->bssid), event->channel, event->authmode, rssi(), s_connects);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *event = data;
        s_disconnects++;
        printf("APP disconnected reason=%u rssi=%d disconnects=%u\n", event->reason, event->rssi, s_disconnects);
#if CONFIG_APP_COEX_TEARDOWN
        if (s_teardown) {
            return;
        }
#endif
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        const ip_event_got_ip_t *event = data;
        s_got_ip++;
#if CONFIG_APP_PHY_HOOKS
        if (!s_t_ip) {
            s_t_ip = esp_timer_get_time();
            char json[640];
            phy_json(json, sizeof json);
            printf("APP phyboot %s", json);
        }
#endif
        printf("APP ip=" IPSTR " gw=" IPSTR " rssi=%d leases=%u uptime_ms=%lld\n", IP2STR(&event->ip_info.ip),
               IP2STR(&event->ip_info.gw), rssi(), s_got_ip, esp_timer_get_time() / 1000);
        start_server();
#if CONFIG_APP_COEX_API
        if (s_got_ip == 1) {
            xTaskCreate(coex_api_task, "coex_api", 3072, NULL, 4, NULL);
        }
#endif
    }
}

void ble_load_start(void);

void app_main(void)
{
#if CONFIG_APP_PHY_HOOKS
    s_t_main = esp_timer_get_time();
    s_reset_reason = esp_reset_reason();
#endif
    printf("APP boot coex-station\n");
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
#if CONFIG_APP_PHY_HOOKS
    phy_cal_mode_for_boot();
#endif
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
#if CONFIG_APP_PHY_HOOKS
    s_t_init0 = esp_timer_get_time();
#endif
    ESP_ERROR_CHECK(esp_wifi_init(&init));
#if CONFIG_APP_COEX_API
    printf("APP coex version=%s\n", esp_coex_version_get());
#endif
#if CONFIG_APP_PHY_HOOKS
    s_t_init1 = esp_timer_get_time();
#endif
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
#if CONFIG_APP_PHY_HOOKS
    ESP_ERROR_CHECK(esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW20));
    s_t_start0 = esp_timer_get_time();
#endif
    ESP_ERROR_CHECK(esp_wifi_start());
#if CONFIG_APP_WIFI_PS_NONE
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    printf("APP ps=none\n");
#endif
#if CONFIG_APP_PHY_HOOKS
    s_t_start1 = esp_timer_get_time();
    phy_cal_report();
#endif
#if CONFIG_APP_EXT_COEX
    ext_coex_start();
#endif
    ble_load_start();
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
#if CONFIG_APP_PHY_HOOKS
        int8_t power = 0;
        esp_wifi_get_max_tx_power(&power);
        uint8_t primary = 0;
        wifi_second_chan_t second = 0;
        esp_wifi_get_channel(&primary, &second);
        printf("APP phystat channel=%u tx_power_qdbm=%d rssi=%d\n", primary, power, rssi_now);
#endif
    }
}
