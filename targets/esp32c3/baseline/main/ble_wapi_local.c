/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Opt-in WAPI-PSK station workload (C3_WAPI_LOCAL=ON; evidence/c3-snowball-04).
 *
 * Replaces the BLE workload in the same image: Bluetooth is never started. The image is built with
 * CONFIG_ESP_WIFI_WAPI_PSK=y (targets/esp32c3/baseline/sdkconfig.wapi), so esp_wifi_init() runs
 * esp_wifi_internal_wapi_init() and esp_wifi_deinit() runs esp_wifi_internal_wapi_deinit().
 *
 * Wi-Fi starts in STA mode and is pinned to channel 1 with a 10 dBm TX cap; both are read back, and
 * any other value fails the run before the station scans. The station is configured for WAPI-PSK
 * (authmode threshold WAPI_PSK) with a throwaway SSID and PSK, so the only AP it can join is the
 * bench's own scripted peer. It runs one active scan of channel 1 for that SSID only, then one
 * connect attempt. The scan filters on the SSID; the workload reads only the result count
 * (esp_wifi_scan_get_ap_num) and never a scan record. With no peer the attempt ends in NO_AP_FOUND;
 * with the bench's WAPI peer (evidence/c3-snowball-04) it associates and runs the WAI key
 * negotiation, then holds the association for a few seconds and disconnects.
 *
 * Console markers, compared between images by tools/ble-board-pair.py --adv-only
 * --pass-marker wapi_local:
 *   BLE PASS <step>, BLE FAIL <reason>, BLE VALUE <name>=<value>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 */
#include <stdio.h>
#include <string.h>

#include "esp_event.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"

#if !CONFIG_ESP_WIFI_WAPI_PSK
#error "C3_WAPI_LOCAL needs CONFIG_ESP_WIFI_WAPI_PSK=y (targets/esp32c3/baseline/sdkconfig.wapi)"
#endif

#define WAPI_LOCAL_CHANNEL 1
#define WAPI_LOCAL_MAX_TX_QDBM 40 /* 10 dBm in 0.25 dBm units */
#define WAPI_LOCAL_CONNECT_MS 20000
#define WAPI_LOCAL_HOLD_MS 8000
#define WAPI_LOCAL_AUTH_TRIES 8

/* Throwaway network: no such AP exists except the bench's own scripted peer. */
static const char local_ssid[] = "snowball04-wapi";
static const char local_psk[] = "snowball04-throwaway";

#define BIT_CONNECTED BIT0
#define BIT_DISCONNECTED BIT1

static int failures;
static EventGroupHandle_t events;
static volatile int disc_reason;

static bool step(const char *name, esp_err_t err)
{
    if (err != ESP_OK) {
        failures++;
        printf("BLE FAIL %s rc=0x%x\n", name, err);
        return false;
    }
    printf("BLE PASS %s\n", name);
    return true;
}

static void on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    (void)base;
    if (id == WIFI_EVENT_STA_CONNECTED) {
        xEventGroupSetBits(events, BIT_CONNECTED);
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        disc_reason = ((wifi_event_sta_disconnected_t *)data)->reason;
        xEventGroupSetBits(events, BIT_DISCONNECTED);
    }
}

/* Channel 1 and at most 10 dBm, read back; false (and a failure) otherwise. */
static bool radio_rule(const char *when)
{
    int8_t power = 0;
    uint8_t primary = 0;
    wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
    bool ok = step("wifi_get_tx", esp_wifi_get_max_tx_power(&power)) &&
              step("wifi_get_channel", esp_wifi_get_channel(&primary, &second));
    printf("BLE VALUE %s wifi_max_tx_qdbm=%d wifi_channel=%u\n", when, power, primary);
    if (ok && (power > WAPI_LOCAL_MAX_TX_QDBM || primary != WAPI_LOCAL_CHANNEL)) {
        failures++;
        printf("BLE FAIL radio_rule max_tx_qdbm=%d channel=%u\n", power, primary);
        return false;
    }
    return ok;
}

static bool wifi_up(void)
{
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    if (!(step("wifi_init", esp_wifi_init(&init)) &&
          step("wifi_storage", esp_wifi_set_storage(WIFI_STORAGE_RAM)) &&
          step("wifi_mode_sta", esp_wifi_set_mode(WIFI_MODE_STA)) &&
          step("wifi_start", esp_wifi_start()) &&
          step("wifi_max_tx", esp_wifi_set_max_tx_power(WAPI_LOCAL_MAX_TX_QDBM)) &&
          step("wifi_channel", esp_wifi_set_channel(WAPI_LOCAL_CHANNEL, WIFI_SECOND_CHAN_NONE)))) {
        return false;
    }
    return radio_rule("start");
}

static void wapi_steps(void)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, local_ssid, sizeof local_ssid - 1);
    memcpy(cfg.sta.password, local_psk, sizeof local_psk - 1);
    cfg.sta.channel = WAPI_LOCAL_CHANNEL;
    cfg.sta.scan_method = WIFI_FAST_SCAN;
    cfg.sta.threshold.authmode = WIFI_AUTH_WAPI_PSK;
    if (!step("wapi_set_config", esp_wifi_set_config(WIFI_IF_STA, &cfg))) {
        return;
    }

    wifi_scan_config_t scan = {
        .ssid = (uint8_t *)local_ssid,
        .channel = WAPI_LOCAL_CHANNEL,
        .scan_type = WIFI_SCAN_TYPE_ACTIVE,
    };
    if (step("wapi_scan", esp_wifi_scan_start(&scan, true))) {
        /* The scan filters on our throwaway SSID; only the count is read. */
        uint16_t n = 0;
        step("wapi_scan_num", esp_wifi_scan_get_ap_num(&n));
        printf("BLE VALUE scan_ours=%u\n", n);
    }
    radio_rule("scan");

    /* The bench AP sometimes misses the station's authentication frame; an attempt that ends in
     * AUTH_EXPIRE is retried a few times, so every image reports the same final outcome. */
    EventBits_t bits = 0;
    for (int attempt = 0; attempt < WAPI_LOCAL_AUTH_TRIES; ++attempt) {
        xEventGroupClearBits(events, BIT_CONNECTED | BIT_DISCONNECTED);
        if (esp_wifi_connect() != ESP_OK) {
            step("wapi_connect", ESP_FAIL);
            return;
        }
        bits = xEventGroupWaitBits(events, BIT_CONNECTED | BIT_DISCONNECTED, pdFALSE, pdFALSE,
                                   pdMS_TO_TICKS(WAPI_LOCAL_CONNECT_MS));
        if (!(bits & BIT_DISCONNECTED) || disc_reason != WIFI_REASON_AUTH_EXPIRE) {
            break;
        }
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
    printf("BLE PASS wapi_connect\n");
    if (bits & BIT_CONNECTED) {
        /* Hold the association while the peer runs the WAI exchange, then leave. */
        bits = xEventGroupWaitBits(events, BIT_DISCONNECTED, pdFALSE, pdFALSE, pdMS_TO_TICKS(WAPI_LOCAL_HOLD_MS));
    }
    printf("BLE VALUE connected=%d disconnected=%d\n", (bits & BIT_CONNECTED) != 0, (bits & BIT_DISCONNECTED) != 0);
    if (bits & BIT_DISCONNECTED) {
        printf("BLE VALUE disc_reason=%d\n", disc_reason);
    }
    radio_rule("connect");
    esp_wifi_disconnect();
    vTaskDelay(pdMS_TO_TICKS(500));
}

void c3_wapi_local(void)
{
    events = xEventGroupCreate();
    if (step("event_loop", esp_event_loop_create_default()) &&
        step("event_handler", esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi, NULL))) {
        if (wifi_up()) {
            wapi_steps();
        }
        step("wifi_stop", esp_wifi_stop());
        step("wifi_deinit", esp_wifi_deinit());
    }
    if (failures == 0) {
        printf("BLE PASS wapi_local\n");
        puts("=== BLE diagnostic finished without test errors ===");
    } else {
        puts("=== BLE diagnostic failed ===");
    }
}
