/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "app_common.h"
#include <stdio.h>
#include <string.h>
#include "esp_rom_crc.h"
#include "esp_event.h"
#include "esp_mac.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

#define GOT_IP BIT0
static EventGroupHandle_t s_events;
static esp_netif_t *s_sta, *s_ap;
static volatile unsigned s_connects, s_disconnects, s_got_ip;
static void (*s_extra)(char *, size_t);
static int s_period_ms;

static int rssi(void)
{
    int value = 0;
    return esp_wifi_sta_get_rssi(&value) == ESP_OK ? value : 0;
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
        const wifi_event_sta_connected_t *event = data;
        s_connects++;
        printf("APP connected bssid=" MACSTR " channel=%u authmode=%d rssi=%d connects=%u uptime_ms=%lld\n",
               MAC2STR(event->bssid), event->channel, event->authmode, rssi(), s_connects,
               esp_timer_get_time() / 1000);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *event = data;
        s_disconnects++;
        xEventGroupClearBits(s_events, GOT_IP);
        printf("APP disconnected reason=%u rssi=%d disconnects=%u\n", event->reason, event->rssi, s_disconnects);
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_START) {
        uint8_t mac[6];
        wifi_config_t config;
        esp_wifi_get_mac(WIFI_IF_AP, mac);
        esp_wifi_get_config(WIFI_IF_AP, &config);
        printf("APP softap ready bssid=" MACSTR " ssid=%s channel=%u authmode=%d\n", MAC2STR(mac),
               (const char *)config.ap.ssid, config.ap.channel, config.ap.authmode);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STACONNECTED) {
        const wifi_event_ap_staconnected_t *event = data;
        printf("APP sta joined mac=" MACSTR " aid=%u\n", MAC2STR(event->mac), event->aid);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STADISCONNECTED) {
        const wifi_event_ap_stadisconnected_t *event = data;
        printf("APP sta left mac=" MACSTR " reason=%u\n", MAC2STR(event->mac), event->reason);
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        const ip_event_got_ip_t *event = data;
        s_got_ip++;
        printf("APP ip=" IPSTR " gw=" IPSTR " rssi=%d leases=%u uptime_ms=%lld\n", IP2STR(&event->ip_info.ip),
               IP2STR(&event->ip_info.gw), rssi(), s_got_ip, esp_timer_get_time() / 1000);
        xEventGroupSetBits(s_events, GOT_IP);
    } else if (base == IP_EVENT && id == IP_EVENT_ASSIGNED_IP_TO_CLIENT) {
        const ip_event_assigned_ip_to_client_t *event = data;
        printf("APP lease ip=" IPSTR " mac=" MACSTR "\n", IP2STR(&event->ip), MAC2STR(event->mac));
    }
}

void app_wifi_init(bool apsta)
{
    s_events = xEventGroupCreate();
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    s_sta = esp_netif_create_default_wifi_sta();
    if (apsta) {
        s_ap = esp_netif_create_default_wifi_ap();
    }
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL, NULL));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT, ESP_EVENT_ANY_ID, on_event, NULL, NULL));
    wifi_config_t config = {
        .sta = {
            .ssid = CONFIG_APP_WIFI_SSID,
            .password = CONFIG_APP_WIFI_PASSWORD,
            .threshold.authmode = WIFI_AUTH_WPA2_PSK,
            .sae_pwe_h2e = WPA3_SAE_PWE_BOTH,
        },
    };
    ESP_ERROR_CHECK(esp_wifi_set_mode(apsta ? WIFI_MODE_APSTA : WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &config));
}

void app_wifi_start(void)
{
    ESP_ERROR_CHECK(esp_wifi_start());
#if CONFIG_APP_WIFI_PS_NONE
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    printf("APP power save none\n");
#endif
}

bool app_wifi_wait_ip(int timeout_ms)
{
    return xEventGroupWaitBits(s_events, GOT_IP, pdFALSE, pdTRUE,
                               timeout_ms < 0 ? portMAX_DELAY : pdMS_TO_TICKS(timeout_ms)) & GOT_IP;
}

bool app_wifi_has_ip(void)
{
    return xEventGroupGetBits(s_events) & GOT_IP;
}

esp_netif_t *app_sta_netif(void)
{
    return s_sta;
}

esp_netif_t *app_ap_netif(void)
{
    return s_ap;
}

uint32_t app_crc32(const void *data, size_t length)
{
    return esp_rom_crc32_le(0, data, length);
}

static void status_task(void *arg)
{
    char extra[256];
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(s_period_ms));
        wifi_ap_record_t ap;
        int8_t rssi_now = esp_wifi_sta_get_ap_info(&ap) == ESP_OK ? ap.rssi : 0;
        esp_netif_ip_info_t ip = {0};
        esp_netif_get_ip_info(s_sta, &ip);
        extra[0] = 0;
        if (s_extra) {
            s_extra(extra, sizeof extra);
        }
        printf("APP status uptime_ms=%lld ip=" IPSTR " rssi=%d connects=%u disconnects=%u heap=%lu min_heap=%lu%s\n",
               esp_timer_get_time() / 1000, IP2STR(&ip.ip), rssi_now, s_connects, s_disconnects,
               (unsigned long)esp_get_free_heap_size(), (unsigned long)esp_get_minimum_free_heap_size(), extra);
    }
}

void app_status_start(int period_ms, void (*extra)(char *buf, size_t size))
{
    s_period_ms = period_ms;
    s_extra = extra;
    xTaskCreate(status_task, "app_status", 3072, NULL, 3, NULL);
}
