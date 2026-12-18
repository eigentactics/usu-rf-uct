/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* libpp mesh-root workload (C3 snowball 07): one board as a fixed ESP-WIFI-MESH root with no
 * children, its router the rig's own AP on channel 6. Mesh start runs the vendor mesh IE init
 * (esp_wifi_vnd_mesh_init -> wifi_mesh_ie_init_progress -> ieee80211_mesh_quick_init and
 * esf_buf_setup_for_mesh); mesh power save runs the mesh TBTT timer; stop and deinit run the
 * quick deinit. Phases, printed as "APP pp <phase> done ...":
 *
 *   mesh-ps     root connected to the router with mesh PS on for CONFIG_APP_PP_PHASE_S
 *   mesh-stop   esp_mesh_stop and esp_mesh_deinit
 *
 * Radio: country 01 channels 1-6 manual, mesh channel 6, board TX capped at 10 dBm; the mesh
 * softAP takes at most one connection (none is expected) and nothing about other devices is
 * printed. */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "esp_event.h"
#include "esp_mesh.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "nvs_flash.h"

#define BIT_IP BIT0
#define BIT_PARENT BIT1

static EventGroupHandle_t s_ev;
static esp_netif_t *s_sta;
static volatile uint32_t s_children, s_tbtt_events;
static const uint8_t MESH_ID[6] = {0x02, 0xc3, 0x57, 0x00, 0x00, 0x07};

static void on_mesh(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (id == MESH_EVENT_PARENT_CONNECTED) {
        /* As ESP-IDF's mesh examples do: the root's station takes its address from the router. */
        if (esp_mesh_is_root()) {
            esp_netif_dhcpc_stop(s_sta);
            esp_netif_dhcpc_start(s_sta);
        }
        xEventGroupSetBits(s_ev, BIT_PARENT);
    }
    else if (id == MESH_EVENT_PARENT_DISCONNECTED)
        xEventGroupClearBits(s_ev, BIT_PARENT);
    else if (id == MESH_EVENT_CHILD_CONNECTED)
        s_children++;
    else if (id == MESH_EVENT_PS_PARENT_DUTY || id == MESH_EVENT_PS_CHILD_DUTY)
        s_tbtt_events++;
}

static void on_ip(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    xEventGroupSetBits(s_ev, BIT_IP);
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
    ESP_ERROR_CHECK(esp_netif_create_default_wifi_mesh_netifs(&s_sta, NULL));
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_ip, NULL);
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    wifi_country_t country = {.cc = "01", .schan = 1, .nchan = 6, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    esp_err_t e_country = esp_wifi_set_country(&country);
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_err_t e_power = esp_wifi_set_max_tx_power(40);
    printf("APP pp boot country=%d set_power=%d\n", e_country, e_power);

    ESP_ERROR_CHECK(esp_mesh_init());
    esp_event_handler_register(MESH_EVENT, ESP_EVENT_ANY_ID, on_mesh, NULL);
    ESP_ERROR_CHECK(esp_mesh_set_type(MESH_ROOT));
    ESP_ERROR_CHECK(esp_mesh_fix_root(true));
    ESP_ERROR_CHECK(esp_mesh_set_max_layer(2));
    ESP_ERROR_CHECK(esp_mesh_enable_ps());
    ESP_ERROR_CHECK(esp_mesh_set_ap_assoc_expire(60));
    ESP_ERROR_CHECK(esp_mesh_set_announce_interval(600, 3300));
    mesh_cfg_t cfg = MESH_INIT_CONFIG_DEFAULT();
    memcpy(&cfg.mesh_id, MESH_ID, 6);
    cfg.channel = 6;
    cfg.allow_channel_switch = false;
    cfg.router.ssid_len = strlen(CONFIG_APP_WIFI_SSID);
    memcpy(cfg.router.ssid, CONFIG_APP_WIFI_SSID, cfg.router.ssid_len);
    strlcpy((char *)cfg.router.password, CONFIG_APP_WIFI_PASSWORD, sizeof cfg.router.password);
    ESP_ERROR_CHECK(esp_mesh_set_ap_authmode(WIFI_AUTH_WPA2_PSK));
    cfg.mesh_ap.max_connection = 1;
    cfg.mesh_ap.nonmesh_max_connection = 0;
    strlcpy((char *)cfg.mesh_ap.password, CONFIG_APP_MESH_AP_PASSWORD, sizeof cfg.mesh_ap.password);
    ESP_ERROR_CHECK(esp_mesh_set_config(&cfg));
    ESP_ERROR_CHECK(esp_mesh_start());
    esp_err_t e_duty = esp_mesh_set_active_duty_cycle(10, MESH_PS_DEVICE_DUTY_REQUEST);

    bool parent = (xEventGroupWaitBits(s_ev, BIT_PARENT, pdFALSE, pdTRUE, pdMS_TO_TICKS(60000)) & BIT_PARENT) != 0;
    bool ip = (xEventGroupWaitBits(s_ev, BIT_IP, pdFALSE, pdTRUE, pdMS_TO_TICKS(30000)) & BIT_IP) != 0;
    wifi_ap_record_t ap = {0};
    esp_wifi_sta_get_ap_info(&ap);
    printf("APP pp connected ip=%d channel=%d authmode=%d root=%d parent=%d\n", ip, ap.primary, (int)ap.authmode,
           esp_mesh_is_root(), parent);
    if (ip) {
        vTaskDelay(pdMS_TO_TICKS(CONFIG_APP_PP_PHASE_S * 1000));
        printf("APP pp mesh-ps done duty=%d ps=%d root=%d still_parent=%d children=%lu\n", e_duty,
               esp_mesh_is_ps_enabled(), esp_mesh_is_root(),
               (xEventGroupGetBits(s_ev) & BIT_PARENT) != 0, (unsigned long)s_children);
        esp_err_t e_stop = esp_mesh_stop();
        esp_err_t e_deinit = esp_mesh_deinit();
        printf("APP pp mesh-stop done stop=%d deinit=%d\n", e_stop, e_deinit);
    }
    printf("APP pp done\n");
}
