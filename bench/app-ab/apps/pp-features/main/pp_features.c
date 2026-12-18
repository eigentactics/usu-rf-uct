/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* libpp feature workload (C3 snowball 07): Wi-Fi station phases that drive libpp paths the
 * cumulative diagnostic never turns on. The host (bench/app-ab/pp_round.py) runs the rig AP on
 * channel 6 and reacts to "APP pp request" lines. Phases, in order:
 *
 *   ps-max        WIFI_PS_MAX_MODEM with listen_interval 3 (TBTT/TSF timers, beacon monitor)
 *   beacon-miss   the host takes its AP down for about 10 s while the station sleeps, then brings it
 *                 back; the station loses beacons, disconnects and reconnects
 *   csi           CSI on for CONFIG_APP_PP_PHASE_S, counting only frames from the AP's BSSID
 *   connectionless  disconnected, ESP-NOW broadcasts on channel 6 with a connectionless wake
 *                 interval (power save while disconnected)
 *
 * Run against a WPA2 AP and against a WPA3-SAE AP (PMF required) for the protected management
 * frame paths. Radio: country 01 channels 1-6 manual (the connect scan never leaves 1-6), board TX
 * capped at 10 dBm. Nothing about other devices is printed: CSI counts frames whose source is the
 * AP's BSSID and drops everything else unread. */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_now.h"
#include "esp_wifi.h"
#include "nvs_flash.h"

#define BIT_IP BIT0
#define BIT_DISC BIT1

static EventGroupHandle_t s_ev;
static volatile bool s_reconnect = true;
static volatile int s_last_reason;
static volatile uint32_t s_disconnects, s_csi_own;
static uint8_t s_bssid[6];

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *d = data;
        s_last_reason = d->reason;
        s_disconnects++;
        xEventGroupClearBits(s_ev, BIT_IP);
        xEventGroupSetBits(s_ev, BIT_DISC);
        if (s_reconnect)
            esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
        const wifi_event_sta_connected_t *c = data;
        memcpy(s_bssid, c->bssid, 6);
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        xEventGroupSetBits(s_ev, BIT_IP);
    }
}

static void csi_cb(void *ctx, wifi_csi_info_t *info)
{
    if (info && memcmp(info->mac, s_bssid, 6) == 0)
        s_csi_own++;
}

static bool wait_ip(int seconds)
{
    return (xEventGroupWaitBits(s_ev, BIT_IP, pdFALSE, pdTRUE, pdMS_TO_TICKS(seconds * 1000)) & BIT_IP) != 0;
}

static void phase_ps_max(void)
{
    esp_err_t e = esp_wifi_set_ps(WIFI_PS_MAX_MODEM);
    vTaskDelay(pdMS_TO_TICKS(CONFIG_APP_PP_PHASE_S * 1000));
    wifi_ps_type_t ps = WIFI_PS_NONE;
    esp_wifi_get_ps(&ps);
    printf("APP pp ps-max done set=%d ps=%d connected=%d\n", e, (int)ps, wait_ip(0));
}

static void phase_beacon_miss(void)
{
    uint32_t before = s_disconnects;
    xEventGroupClearBits(s_ev, BIT_DISC);
    /* The host takes its AP down on this line and brings it back about 10 s later. */
    printf("APP pp request ap-down\n");
    bool lost = (xEventGroupWaitBits(s_ev, BIT_DISC, pdFALSE, pdTRUE, pdMS_TO_TICKS(30000)) & BIT_DISC) != 0;
    int reason = s_last_reason;
    bool back = wait_ip(90);
    printf("APP pp beacon-miss done lost=%d reason=%d reconnected=%d disconnects=%lu\n", lost, reason, back,
           (unsigned long)(s_disconnects - before));
    esp_wifi_set_ps(WIFI_PS_MIN_MODEM);
}

static void phase_csi(void)
{
    wifi_csi_config_t cfg = {
        .lltf_en = true, .htltf_en = true, .stbc_htltf2_en = true, .ltf_merge_en = true,
        .channel_filter_en = true, .manu_scale = false, .shift = 0,
    };
    s_csi_own = 0;
    esp_err_t e1 = esp_wifi_set_csi_config(&cfg);
    esp_err_t e2 = esp_wifi_set_csi_rx_cb(csi_cb, NULL);
    esp_err_t e3 = esp_wifi_set_csi(true);
    vTaskDelay(pdMS_TO_TICKS(CONFIG_APP_PP_PHASE_S * 1000));
    esp_err_t e4 = esp_wifi_set_csi(false);
    printf("APP pp csi done config=%d cb=%d on=%d off=%d own_frames_nonzero=%d\n", e1, e2, e3, e4, s_csi_own > 0);
}

static void phase_connectionless(void)
{
    s_reconnect = false;
    esp_wifi_disconnect();
    vTaskDelay(pdMS_TO_TICKS(1000));
    esp_err_t e_ch = esp_wifi_set_channel(6, WIFI_SECOND_CHAN_NONE);
    esp_err_t e_wake = esp_wifi_connectionless_module_set_wake_interval(100);
    esp_err_t e_init = esp_now_init();
    esp_now_peer_info_t peer = {.channel = 6, .ifidx = WIFI_IF_STA, .encrypt = false};
    memset(peer.peer_addr, 0xff, 6);
    esp_err_t e_peer = esp_now_add_peer(&peer);
    int sent_ok = 0;
    static const uint8_t payload[] = "c3 snowball 07";
    for (int i = 0; i < 20; i++) {
        if (esp_now_send(peer.peer_addr, payload, sizeof payload) == ESP_OK)
            sent_ok++;
        vTaskDelay(pdMS_TO_TICKS(500));
    }
    esp_err_t e_deinit = esp_now_deinit();
    printf("APP pp connectionless done channel=%d wake=%d init=%d peer=%d sent_ok=%d deinit=%d\n", e_ch, e_wake,
           e_init, e_peer, sent_ok, e_deinit);
}

void app_main(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    s_ev = xEventGroupCreate();
    esp_netif_init();
    esp_event_loop_create_default();
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL);
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL);
    wifi_country_t country = {.cc = "01", .schan = 1, .nchan = 6, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    esp_err_t e_country = esp_wifi_set_country(&country);
    wifi_config_t cfg = {0};
    strlcpy((char *)cfg.sta.ssid, CONFIG_APP_WIFI_SSID, sizeof cfg.sta.ssid);
    strlcpy((char *)cfg.sta.password, CONFIG_APP_WIFI_PASSWORD, sizeof cfg.sta.password);
    cfg.sta.channel = 6;
    cfg.sta.listen_interval = 3;
    cfg.sta.pmf_cfg.capable = true;
    cfg.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_err_t e_power = esp_wifi_set_max_tx_power(40);
    printf("APP pp boot country=%d set_power=%d\n", e_country, e_power);
    esp_wifi_connect();
    bool ip = wait_ip(60);
    wifi_ap_record_t ap = {0};
    esp_wifi_sta_get_ap_info(&ap);
    printf("APP pp connected ip=%d channel=%d authmode=%d\n", ip, ap.primary, (int)ap.authmode);
    if (ip) {
        phase_ps_max();
        phase_beacon_miss();
        phase_csi();
        phase_connectionless();
    }
    printf("APP pp done\n");
}
