/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* PS mesh: an ESP-WIFI-MESH node with mesh power save enabled, plus the power_trace proxies
 * (bench/power-trace) built with C3_POWER_TRACE_MESH=ON, so the esp_mesh_pm_* hooks link.
 *
 * Setup follows ESP-IDF's examples/mesh/internal_communication: PS enabled before
 * esp_mesh_start, longer AP association expiry and announce interval for a small duty cycle,
 * and the device and network duty cycles set after the start. CONFIG_APP_MESH_ROLE fixes the
 * root (1) or makes a node of a fixed-root network (2); 0 lets the network vote. A non-root node
 * sends a small packet to the root every CONFIG_APP_MESH_SEND_MS, so the TX-data path runs.
 * The root (the only node with an upstream router) does not duty-cycle; its children do. */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "esp_event.h"
#include "esp_mac.h"
#include "esp_mesh.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "power_trace.h"

static const uint8_t s_mesh_id[6] = {0x02, 0x43, 0x33, 0x50, 0x4d, 0x01};
static volatile int s_connected;
static unsigned s_sent, s_send_err, s_received;

static void mesh_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    switch (id) {
    case MESH_EVENT_PARENT_CONNECTED: {
        mesh_event_connected_t *c = data;
        s_connected = 1;
        printf("APP mesh parent connected layer=%d root=%d parent=" MACSTR " duty=%d\n",
               esp_mesh_get_layer(), esp_mesh_is_root(), MAC2STR(c->connected.bssid), c->duty);
        break;
    }
    case MESH_EVENT_PARENT_DISCONNECTED:
        s_connected = 0;
        printf("APP mesh parent disconnected reason=%d\n",
               ((mesh_event_disconnected_t *)data)->reason);
        break;
    case MESH_EVENT_CHILD_CONNECTED:
        printf("APP mesh child connected " MACSTR "\n", MAC2STR(((mesh_event_child_connected_t *)data)->mac));
        break;
    case MESH_EVENT_CHILD_DISCONNECTED:
        printf("APP mesh child disconnected " MACSTR "\n", MAC2STR(((mesh_event_child_disconnected_t *)data)->mac));
        break;
    case MESH_EVENT_PS_PARENT_DUTY:
        printf("APP mesh ps parent duty=%d\n", ((mesh_event_ps_duty_t *)data)->duty);
        break;
    case MESH_EVENT_PS_CHILD_DUTY: {
        mesh_event_ps_duty_t *d = data;
        printf("APP mesh ps child " MACSTR " duty=%d\n", MAC2STR(d->child_connected.mac), d->duty);
        break;
    }
    default:
        printf("APP mesh event %" PRId32 " layer=%d root=%d\n", id, esp_mesh_get_layer(), esp_mesh_is_root());
        break;
    }
}

static void rx_task(void *arg)
{
    (void)arg;
    static uint8_t buf[64];
    for (;;) {
        mesh_addr_t from;
        mesh_data_t data = {.data = buf, .size = sizeof buf};
        int flag = 0;
        if (esp_mesh_recv(&from, &data, portMAX_DELAY, &flag, NULL, 0) == ESP_OK) {
            s_received++;
        }
    }
}

static void status_task(void *arg)
{
    (void)arg;
    int64_t next_send = 0;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        int64_t now = esp_timer_get_time() / 1000;
        if (CONFIG_APP_MESH_SEND_MS && s_connected && !esp_mesh_is_root() && now >= next_send) {
            next_send = now + CONFIG_APP_MESH_SEND_MS;
            uint8_t payload[32] = "ps-mesh ping";
            mesh_data_t data = {.data = payload, .size = sizeof payload, .proto = MESH_PROTO_BIN,
                                .tos = MESH_TOS_P2P};
            if (esp_mesh_send(NULL, &data, 0, NULL, 0) == ESP_OK) s_sent++; else s_send_err++;
        }
        if (now % 5000 < 1000) {
            int dev = 0, dev_type = 0, nwk = 0, mins = 0, nwk_type = 0, rule = 0;
            esp_mesh_get_active_duty_cycle(&dev, &dev_type);
            esp_mesh_get_network_duty_cycle(&nwk, &mins, &nwk_type, &rule);
            printf("APP status uptime_ms=%" PRId64 " layer=%d root=%d connected=%d routing=%d ps=%d dev_duty=%d nwk_duty=%d"
                   " running_duty=%d"
                   " sent=%u send_err=%u received=%u heap=%" PRIu32 "\n",
                   now, esp_mesh_get_layer(), esp_mesh_is_root(), s_connected, esp_mesh_get_routing_table_size(),
                   esp_mesh_is_ps_enabled(), dev, nwk, esp_mesh_get_running_active_duty_cycle(), s_sent, s_send_err, s_received, esp_get_free_heap_size());
        }
    }
}

void app_main(void)
{
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(esp_netif_create_default_wifi_mesh_netifs(NULL, NULL));
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_mesh_init());
    ESP_ERROR_CHECK(esp_event_handler_register(MESH_EVENT, ESP_EVENT_ANY_ID, mesh_event, NULL));
    ESP_ERROR_CHECK(esp_mesh_set_max_layer(6));
    ESP_ERROR_CHECK(esp_mesh_set_vote_percentage(1));
    if (CONFIG_APP_MESH_ROLE == 1) {
        ESP_ERROR_CHECK(esp_mesh_set_type(MESH_ROOT));
    }
    if (CONFIG_APP_MESH_ROLE != 0) {
        ESP_ERROR_CHECK(esp_mesh_fix_root(true));
    }
    ESP_ERROR_CHECK(esp_mesh_enable_ps());
    ESP_ERROR_CHECK(esp_mesh_set_ap_assoc_expire(60));
    ESP_ERROR_CHECK(esp_mesh_set_announce_interval(600, 3300));

    mesh_cfg_t mesh = MESH_INIT_CONFIG_DEFAULT();
    memcpy(&mesh.mesh_id, s_mesh_id, sizeof s_mesh_id);
    mesh.channel = CONFIG_APP_MESH_CHANNEL;
    mesh.router.ssid_len = strlen(CONFIG_APP_MESH_ROUTER_SSID);
    memcpy(mesh.router.ssid, CONFIG_APP_MESH_ROUTER_SSID, mesh.router.ssid_len);
    memcpy(mesh.router.password, CONFIG_APP_MESH_ROUTER_PASSWORD, strlen(CONFIG_APP_MESH_ROUTER_PASSWORD));
    mesh.mesh_ap.max_connection = 4;
    memcpy(mesh.mesh_ap.password, "c3meshps", 8);
    ESP_ERROR_CHECK(esp_mesh_set_ap_authmode(WIFI_AUTH_WPA2_PSK));
    ESP_ERROR_CHECK(esp_mesh_set_config(&mesh));
    ESP_ERROR_CHECK(esp_mesh_start());
    ESP_ERROR_CHECK(esp_mesh_set_active_duty_cycle(CONFIG_APP_MESH_PS_DEV_DUTY, MESH_PS_DEVICE_DUTY_REQUEST));
    ESP_ERROR_CHECK(esp_mesh_set_network_duty_cycle(CONFIG_APP_MESH_PS_NWK_DUTY, -1, MESH_PS_NETWORK_DUTY_APPLIED_ENTIRE));
    printf("APP boot ps-mesh role=%d root_fixed=%d ps=%d channel=%d\n", CONFIG_APP_MESH_ROLE,
           esp_mesh_is_root_fixed(), esp_mesh_is_ps_enabled(), CONFIG_APP_MESH_CHANNEL);
    power_trace_start(CONFIG_APP_PWR_REPORT_MS);
    xTaskCreate(rx_task, "meshrx", 3072, NULL, 5, NULL);
    xTaskCreate(status_task, "status", 3072, NULL, 4, NULL);
}
