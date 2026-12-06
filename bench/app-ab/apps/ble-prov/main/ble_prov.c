/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* BLE provisioning: the ordinary network_provisioning (formerly wifi_prov_mgr) BLE scheme for
 * retail/ours A/B runs (round 5).
 *
 * With empty NVS the board is unprovisioned: it starts the BLE provisioning service
 * CONFIG_APP_PROV_SERVICE_NAME (NimBLE, security 1 with CONFIG_APP_PROV_POP). The host's
 * esp_prov.py sends the rig AP's SSID and passphrase; the manager joins it, reports success
 * back over BLE, stops the service and frees the BT memory. The board then prints its IP.
 * CONFIG_APP_WIFI_SSID/PASSWORD are not used: the credentials come only over BLE.
 * Serial: "APP prov ..." for each manager and transport event, then "APP ip=".
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "esp_event.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "network_provisioning/manager.h"
#include "network_provisioning/scheme_ble.h"
#include "nvs_flash.h"
#include "protocomm_ble.h"

static long long ms(void)
{
    return esp_timer_get_time() / 1000;
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == NETWORK_PROV_EVENT) {
        switch (id) {
        case NETWORK_PROV_START:
            printf("APP prov start uptime_ms=%lld\n", ms());
            break;
        case NETWORK_PROV_WIFI_CRED_RECV: {
            const wifi_sta_config_t *config = data;
            printf("APP prov cred ssid=%s uptime_ms=%lld\n", (const char *)config->ssid, ms());
            break;
        }
        case NETWORK_PROV_WIFI_CRED_FAIL: {
            const network_prov_wifi_sta_fail_reason_t *reason = data;
            printf("APP prov cred_fail reason=%d uptime_ms=%lld\n", (int)*reason, ms());
            network_prov_mgr_reset_wifi_sm_state_on_failure();
            break;
        }
        case NETWORK_PROV_WIFI_CRED_SUCCESS:
            printf("APP prov cred_success uptime_ms=%lld\n", ms());
            break;
        case NETWORK_PROV_END:
            printf("APP prov end uptime_ms=%lld\n", ms());
            network_prov_mgr_deinit();
            printf("APP prov deinit uptime_ms=%lld heap=%lu\n", ms(), (unsigned long)esp_get_free_heap_size());
            break;
        default:
            break;
        }
    } else if (base == PROTOCOMM_TRANSPORT_BLE_EVENT) {
        printf("APP prov ble %s uptime_ms=%lld\n", id == PROTOCOMM_TRANSPORT_BLE_CONNECTED ? "connected" : "disconnected",
               ms());
    } else if (base == PROTOCOMM_SECURITY_SESSION_EVENT) {
        printf("APP prov session event=%" PRId32 " uptime_ms=%lld\n", id, ms());
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
        const wifi_event_sta_connected_t *event = data;
        printf("APP connected bssid=" MACSTR " channel=%u authmode=%d uptime_ms=%lld\n", MAC2STR(event->bssid),
               event->channel, event->authmode, ms());
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *event = data;
        printf("APP disconnected reason=%u uptime_ms=%lld\n", event->reason, ms());
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        const ip_event_got_ip_t *event = data;
        printf("APP ip=" IPSTR " gw=" IPSTR " uptime_ms=%lld\n", IP2STR(&event->ip_info.ip), IP2STR(&event->ip_info.gw),
               ms());
    }
}

void app_main(void)
{
    printf("APP boot ble-prov\n");
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(esp_event_handler_register(NETWORK_PROV_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(PROTOCOMM_TRANSPORT_BLE_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(PROTOCOMM_SECURITY_SESSION_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    network_prov_mgr_config_t config = {
        .scheme = network_prov_scheme_ble,
        .scheme_event_handler = NETWORK_PROV_SCHEME_BLE_EVENT_HANDLER_FREE_BTDM,
    };
    ESP_ERROR_CHECK(network_prov_mgr_init(config));
    bool provisioned = false;
    ESP_ERROR_CHECK(network_prov_mgr_is_wifi_provisioned(&provisioned));
    printf("APP prov provisioned=%d\n", provisioned);
    if (provisioned) {
        network_prov_mgr_deinit();
        ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
        ESP_ERROR_CHECK(esp_wifi_start());
    } else {
        ESP_ERROR_CHECK(network_prov_mgr_start_provisioning(NETWORK_PROV_SECURITY_1, CONFIG_APP_PROV_POP,
                                                            CONFIG_APP_PROV_SERVICE_NAME, NULL));
        printf("APP prov advertising name=%s uptime_ms=%lld\n", CONFIG_APP_PROV_SERVICE_NAME, ms());
    }
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        printf("APP status uptime_ms=%lld heap=%lu min_heap=%lu\n", ms(), (unsigned long)esp_get_free_heap_size(),
               (unsigned long)esp_get_minimum_free_heap_size());
    }
}
