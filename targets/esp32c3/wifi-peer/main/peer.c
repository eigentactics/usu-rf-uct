/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
// Peer board for the candidates-03 steps (tools/check-wifi-workloads.sh). It runs the retail IDF stack unchanged and
// gives the board under test something to talk to:
//   - a hidden SoftAP on the rig channel with ftm_responder set (FTM initiator steps);
//   - an ESP-NOW peer that answers the board's "c3n ..." messages, plain and then with a
//     local master key, so the board receives (and decrypts) ESP-NOW action frames.
// Radio rules: the SoftAP is hidden, uses locally administered MACs and stays on the rig's
// channel at the rig's TX cap; ESP-NOW replies go only to C3_PEER_BOARD_MAC.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_event.h"
#include "esp_mac.h"
#include "esp_now.h"
#include "esp_random.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs_flash.h"

static const uint8_t board[6] = {C3_PEER_BOARD_MAC_BYTES};
static const uint8_t pmk[16] = "c3-cand3-pmk-01";
static const uint8_t lmk[16] = "c3-cand3-lmk-01";

typedef struct {
    int len;
    char text[32];
} message_t;

static QueueHandle_t inbox;
static volatile int sent_status = -1;

static void on_recv(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    if (memcmp(info->src_addr, board, 6) != 0 || len <= 0) {
        return;
    }
    message_t message = {.len = len < 31 ? len : 31};
    memcpy(message.text, data, message.len);
    xQueueSend(inbox, &message, 0);
}

static void on_sent(const esp_now_send_info_t *info, esp_now_send_status_t status)
{
    (void)info;
    sent_status = status;
}

static void reply(const char *text)
{
    sent_status = -1;
    esp_err_t err = esp_now_send(board, (const uint8_t *)text, strlen(text) + 1);
    for (int i = 0; i < 40 && sent_status < 0; i++) {
        vTaskDelay(pdMS_TO_TICKS(5));
    }
    printf("PEER reply %s err=0x%x status=%d\n", text, (unsigned)err, sent_status);
}

static void set_peer(bool encrypt)
{
    esp_now_peer_info_t peer = {.channel = 0, .ifidx = WIFI_IF_STA, .encrypt = encrypt};
    memcpy(peer.peer_addr, board, 6);
    memcpy(peer.lmk, lmk, 16);
    if (esp_now_is_peer_exist(board)) {
        esp_now_del_peer(board);
    }
    printf("PEER board peer encrypt=%d err=0x%x\n", encrypt, (unsigned)esp_now_add_peer(&peer));
}

static void on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id == WIFI_EVENT_AP_STACONNECTED) {
        const wifi_event_ap_staconnected_t *event = data;
        printf("PEER ap station joined " MACSTR "\n", MAC2STR(event->mac));
    }
}

#ifdef C3_PEER_MESH
#include "esp_mesh.h"
// Mesh node: joins the board's fixed-root mesh (mesh ID C3_MESH_ID, the rig channel, the rig
// AP as router) and answers "c3m ping N" from the root with "c3m pong N"; it also sends one
// "c3m up" to the root when it joins. Everything stays on the rig channel, except that as fixed root
// it moves the mesh to channel 6 or 1 when a node asks ("c3m switch N", round F2) and signals its
// duty under PS when asked ("c3m duty N", round F2).
#ifdef C3_PEER_MESH_ID_BYTES
// Mesh scenarios (C3_MESH_SCENARIOS on the board): per-round random mesh ID and mesh-AP password from
// the environment, no router (the router SSID is random and nonexistent).
static const uint8_t mesh_id[6] = {C3_PEER_MESH_ID_BYTES};
#define PEER_MESH_PSK C3_PEER_MESH_PSK
#else
static const uint8_t mesh_id[6] = {0x02, 0x43, 0x33, 0x45, 0x58, 0x30};
#define PEER_MESH_PSK "c3cand3mesh01"
#endif

static void on_mesh(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    printf("PEER mesh event %ld layer=%d root=%d\n", (long)id, esp_mesh_get_layer(), esp_mesh_is_root());
}

static void mesh_up(void)
{
    ESP_ERROR_CHECK(esp_mesh_init());
    ESP_ERROR_CHECK(esp_event_handler_register(MESH_EVENT, ESP_EVENT_ANY_ID, on_mesh, NULL));
#ifdef C3_PEER_MESH_ROOT
    ESP_ERROR_CHECK(esp_mesh_set_type(MESH_ROOT));  // scenario b: the peer is the fixed root
#endif
#if defined(C3_PEER_MESH_SELF) && !defined(C3_PEER_MESH_NOCONFLICT)
    ESP_ERROR_CHECK(esp_mesh_allow_root_conflicts(true));  // scenario x: self-organised, elected root
#elif !defined(C3_PEER_MESH_SELF)
    ESP_ERROR_CHECK(esp_mesh_fix_root(true));
#endif
#ifdef C3_PEER_MESH_NOCONFLICT
    ESP_ERROR_CHECK(esp_mesh_allow_root_conflicts(false));  /* QUEUE-2 S4 B redo (qs4c/qs4d) */
    printf("PEER mesh root conflicts allowed=%d\n", esp_mesh_is_root_conflicts_allowed());
#endif
#if defined(C3_PEER_MESH_LAYERS4)
    ESP_ERROR_CHECK(esp_mesh_set_max_layer(4));  /* QUEUE-2 S5 redo (2026-12-23): as the measured board */
#elif defined(C3_PEER_MESH_LAYERS3)
    ESP_ERROR_CHECK(esp_mesh_set_max_layer(3));  /* QUEUE-2 S5 redesign: the measured board joins at layer 3 */
#else
    ESP_ERROR_CHECK(esp_mesh_set_max_layer(2));
#endif
#ifdef C3_PEER_MESH_PS
    ESP_ERROR_CHECK(esp_mesh_enable_ps());  // scenario c: mesh power save on both nodes
    ESP_ERROR_CHECK(esp_mesh_set_ap_assoc_expire(60));
#else
    ESP_ERROR_CHECK(esp_mesh_disable_ps());
    ESP_ERROR_CHECK(esp_mesh_set_ap_assoc_expire(10));
#endif
    mesh_cfg_t cfg = MESH_INIT_CONFIG_DEFAULT();
    memcpy(cfg.mesh_id.addr, mesh_id, 6);
    cfg.channel = C3_PEER_CHANNEL;
    cfg.router.ssid_len = sizeof C3_PEER_ROUTER_SSID - 1;
    memcpy(cfg.router.ssid, C3_PEER_ROUTER_SSID, cfg.router.ssid_len);
    memcpy(cfg.router.password, C3_PEER_ROUTER_PSK, sizeof C3_PEER_ROUTER_PSK - 1);
#ifdef C3_PEER_MESH_ROUTER_BSSID
    static const uint8_t router_bssid[6] = {0x02, 0x43, 0x33, 0x50, 0x52, 0x01};  /* scenario m4: as the board's config */
    memcpy(cfg.router.bssid, router_bssid, 6);
#endif
    ESP_ERROR_CHECK(esp_mesh_set_ap_authmode(WIFI_AUTH_WPA2_PSK));
#ifdef C3_PEER_MESH_SLOTS2
    cfg.mesh_ap.max_connection = 2;  /* QUEUE-2 S5 redesign: the root's second slot, set before esp_mesh_start */
#else
    cfg.mesh_ap.max_connection = 1;
#endif
    cfg.mesh_ap.nonmesh_max_connection = 0;
    memcpy(cfg.mesh_ap.password, PEER_MESH_PSK, sizeof PEER_MESH_PSK - 1);
#if defined(C3_PEER_MESH_ID_BYTES) && defined(C3_PEER_MESH_FOLLOW)
    cfg.allow_channel_switch = true;  // scenario w: follow the board root's switch (channels 1 and 6)
#elif defined(C3_PEER_MESH_ID_BYTES)
    cfg.allow_channel_switch = false;
#endif
    ESP_ERROR_CHECK(esp_mesh_set_config(&cfg));
#ifdef C3_PEER_MESH_BI1000
    printf("PEER mesh beacon interval 1000 err=0x%x\n", (unsigned)esp_mesh_set_beacon_interval(1000));  /* QUEUE-2 S4 A1 */
#endif
    ESP_ERROR_CHECK(esp_mesh_start());
#ifdef C3_PEER_MESH_TXSTEP_UP
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(8));  /* QUEUE-2 S5 TX steering: start at 2 dBm, raise later (<= cap) */
#else
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(C3_PEER_TX_DBM * 4));
#endif
#ifdef C3_PEER_MESH_PS
    ESP_ERROR_CHECK(esp_mesh_set_active_duty_cycle(25, MESH_PS_DEVICE_DUTY_REQUEST));
#endif
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("PEER mesh started channel=%d power_qdbm=%d\n", C3_PEER_CHANNEL, power);
}

#if defined(C3_PEER_MESH_TXSTEP_UP) || defined(C3_PEER_MESH_TXSTEP_DOWN)
// QUEUE-2 S5 TX steering (coordinator ruling 2026-12-23): one TX power step 150 s after mesh start. UP: 2 dBm -> the
// cap (C3_PEER_TX_DBM, <= 10 dBm); DOWN: the cap -> 2 dBm. Only ever at or below the cap; read back and logged.
static void txstep_check(TickType_t start, bool *done)
{
    if (*done || xTaskGetTickCount() - start < pdMS_TO_TICKS(150000))
        return;
    *done = true;
#ifdef C3_PEER_MESH_TXSTEP_UP
    esp_err_t err = esp_wifi_set_max_tx_power(C3_PEER_TX_DBM * 4);
#else
    esp_err_t err = esp_wifi_set_max_tx_power(8);
#endif
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("PEER mesh txstep err=0x%x power_qdbm=%d cap_ok=%d\n", (unsigned)err, power, power <= C3_PEER_TX_DBM * 4);
}
#endif

static void mesh_main(void)
{
    mesh_up();
#if defined(C3_PEER_MESH_TXSTEP_UP) || defined(C3_PEER_MESH_TXSTEP_DOWN)
    const TickType_t txstep_start = xTaskGetTickCount();
    bool txstep_done = false;
#endif

    static uint8_t buffer[64];
    bool announced = false;
    for (;;) {
#if defined(C3_PEER_MESH_TXSTEP_UP) || defined(C3_PEER_MESH_TXSTEP_DOWN)
        txstep_check(txstep_start, &txstep_done);
#endif
        if (!announced && esp_mesh_is_device_active() && esp_mesh_get_layer() == 2) {
            mesh_data_t up = {.data = (uint8_t *)"c3m up", .size = 7, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_P2P};
            esp_err_t err = esp_mesh_send(NULL, &up, MESH_DATA_P2P, NULL, 0);
            printf("PEER mesh up sent err=0x%x\n", (unsigned)err);
            announced = err == ESP_OK;
        }
        mesh_addr_t from;
        mesh_data_t data = {.data = buffer, .size = sizeof buffer - 1};
        int flag = 0;
        esp_err_t err = esp_mesh_recv(&from, &data, 1000, &flag, NULL, 0);
        if (err != ESP_OK) {
            if (esp_mesh_get_layer() != 2) {
                announced = false;
            }
            continue;
        }
        buffer[data.size] = 0;
        printf("PEER mesh got %s from " MACSTR "\n", (char *)buffer, MAC2STR(from.addr));
        if (strncmp((char *)buffer, "c3m leave soft", 14) == 0) {
            // Scenarios a/b: leave gracefully, then join again ("c3m leave soft N": wait N s, default 5).
            int pause = atoi((char *)buffer + 14);
            pause = pause > 0 && pause <= 300 ? pause : 5;
            // esp_mesh_stop() leaves the stack uninitialised: deinit, wait, then bring it up again.
            printf("PEER mesh stop err=0x%x\n", (unsigned)esp_mesh_stop());
            esp_event_handler_unregister(MESH_EVENT, ESP_EVENT_ANY_ID, on_mesh);
            printf("PEER mesh deinit err=0x%x\n", (unsigned)esp_mesh_deinit());
            vTaskDelay(pdMS_TO_TICKS(pause * 1000));
            printf("PEER wifi start err=0x%x\n", (unsigned)esp_wifi_start());
            mesh_up();
            announced = false;
            continue;
        }
        if (strcmp((char *)buffer, "c3m leave hard") == 0) {
            // Scenario a: vanish without a word (the root sees association expiry), then reboot.
            puts("PEER mesh reset");
            fflush(stdout);
            esp_restart();
        }
        if (strcmp((char *)buffer, "c3m group join") == 0) {
            // Scenario d: join the root's group, then confirm.
            static const mesh_addr_t group = {.addr = {0x01, 0x00, 0x5e, 0xc3, 0x00, 0x01}};
            esp_err_t gerr = esp_mesh_set_group_id(&group, 1);
            mesh_data_t ok = {.data = (uint8_t *)"c3m group ok", .size = 13, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_P2P};
            printf("PEER mesh group err=0x%x reply=0x%x\n", (unsigned)gerr, (unsigned)esp_mesh_send(NULL, &ok, MESH_DATA_P2P, NULL, 0));
            continue;
        }
        if (strcmp((char *)buffer, "c3m tods") == 0) {
            // Scenario d: one packet toward an external address (192.0.2.1:7, a documentation
            // address; the root reads it with esp_mesh_recv_toDS and drops it: there is no router).
            mesh_addr_t ds = {.mip = {.ip4 = {.addr = 0x010200c0}, .port = 7}};
            mesh_data_t up = {.data = (uint8_t *)"c3m tods data", .size = 14, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_P2P};
            esp_err_t terr = esp_mesh_send(&ds, &up, MESH_DATA_TODS, NULL, 0);
            mesh_data_t ok = {.data = (uint8_t *)"c3m tods sent", .size = 14, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_P2P};
            printf("PEER mesh tods err=0x%x reply=0x%x\n", (unsigned)terr, (unsigned)esp_mesh_send(NULL, &ok, MESH_DATA_P2P, NULL, 0));
            continue;
        }
        if (strncmp((char *)buffer, "c3m switch", 10) == 0) {
            // Round F2 (coordinator-approved 2026-12-20): the fixed root moves this mesh to channel 6 or 1
            // with a channel switch announcement (5 beacons); any other channel is refused.
            int ch = atoi((char *)buffer + 10);
            if (esp_mesh_is_root() && (ch == 1 || ch == 6)) {
                printf("PEER mesh switch %d err=0x%x\n", ch, (unsigned)esp_mesh_switch_channel(NULL, ch, 5));
            } else {
                printf("PEER mesh switch %d refused root=%d\n", ch, esp_mesh_is_root());
            }
            continue;
        }
        if (strcmp((char *)buffer, "c3m waive") == 0) {
            // Scenario x (F1 redesign, coordinator-approved 2026-12-20): the elected root hands over its role.
            mesh_vote_t vote = {.percentage = 0.9f, .is_rc_specified = false, .config = {.attempts = 15}};
            printf("PEER mesh waive root=%d err=0x%x\n", esp_mesh_is_root(),
                   esp_mesh_is_root() ? (unsigned)esp_mesh_waive_root(&vote, MESH_VOTE_REASON_ROOT_INITIATED) : 0u);
            continue;
        }
        if (strcmp((char *)buffer, "c3m duty30") == 0) {
            // QUEUE-2 S4 A2: duty signaling once a second for 30 s (one forwarding attempt each).
            unsigned ok = 0;
            esp_err_t last = ESP_OK;
            for (int i = 0; i < 30; i++) {
                last = esp_mesh_ps_duty_signaling(1);
                ok += last == ESP_OK;
                vTaskDelay(pdMS_TO_TICKS(1000));
            }
            printf("PEER mesh duty30 ok=%u last=0x%x ps=%d\n", ok, (unsigned)last, esp_mesh_is_ps_enabled());
            continue;
        }
        if (strcmp((char *)buffer, "c3m deauth") == 0) {
            // QUEUE-2 S4 A3: deauthenticate the asking child by its AID on this node's mesh AP.
            uint16_t aid = 0;
            esp_err_t aerr = esp_wifi_ap_get_sta_aid(from.addr, &aid);
            printf("PEER mesh deauth aid err=0x%x deauth=0x%x\n", (unsigned)aerr,
                   aerr == ESP_OK ? (unsigned)esp_wifi_deauth_sta(aid) : 0u);
            continue;
        }
        if (strncmp((char *)buffer, "c3m duty", 8) == 0) {
            // Round F2 (coordinator-approved 2026-12-20), scenario v: duty signaling under mesh PS
            // ("c3m duty N", N in 1..5 forwarding attempts).
            int fwd = atoi((char *)buffer + 8);
            fwd = fwd >= 1 && fwd <= 5 ? fwd : 1;
            printf("PEER mesh duty signaling %d err=0x%x ps=%d\n", fwd, (unsigned)esp_mesh_ps_duty_signaling(fwd),
                   esp_mesh_is_ps_enabled());
            continue;
        }
        if (strncmp((char *)buffer, "c3m ping", 8) == 0) {
            char text[80];
            snprintf(text, sizeof text, "c3m pong%s", (char *)buffer + 8);
            mesh_data_t pong = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN,
                                .tos = MESH_TOS_P2P};
            // A child answers the root (NULL); the root answers the sender.
            printf("PEER mesh pong err=0x%x\n",
                   (unsigned)esp_mesh_send(esp_mesh_is_root() ? &from : NULL, &pong, MESH_DATA_P2P, NULL, 0));
        }
    }
}
#endif

#ifdef C3_PEER_STA_RELAY
#include "esp_private/wifi.h"
#include "esp_attr.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
// Scenario z5 (board queue item 5): a station of the board's SoftAP. LR protocol bit on; WPA2 or SAE as the SoftAP
// offers (PMF capable, SAE PWE both). Rejoins 1 s after any disconnect; while connected, sends one frame every
// 200 ms to C3_PEER_RELAY_MAC (local experimental EtherType 0x88b5), which the board's SoftAP relays.
static volatile bool relay_up;
static volatile unsigned relay_joins, relay_drops;
static void relay_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    if (id == WIFI_EVENT_STA_CONNECTED) {
        relay_up = true;
        relay_joins++;
        printf("PEER relay joined %u\n", relay_joins);
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        relay_up = false;
        relay_drops++;
    }
}

static void relay_main(void)
{
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, relay_on_wifi, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    const uint8_t sta_mac[6] = {C3_PEER_STA_MAC_BYTES};
    ESP_ERROR_CHECK(esp_wifi_set_mac(WIFI_IF_STA, sta_mac));
    ESP_ERROR_CHECK(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N |
                                                       WIFI_PROTOCOL_LR));
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_PEER_ROUTER_SSID, sizeof C3_PEER_ROUTER_SSID - 1);
    memcpy(cfg.sta.password, C3_PEER_ROUTER_PSK, sizeof C3_PEER_ROUTER_PSK - 1);
    cfg.sta.channel = C3_PEER_CHANNEL;
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    cfg.sta.pmf_cfg.capable = true;
    cfg.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
#if defined(C3_PEER_Q2_LEAD) || defined(C3_PEER_S1)
    cfg.sta.listen_interval = 10;
#endif
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
#ifdef C3_PEER_Q2_LEAD
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_MAX_MODEM));
    static RTC_NOINIT_ATTR uint32_t q2_reset_magic;
    bool q2_after_reset = q2_reset_magic == 0xc3a4e5f6u;
    q2_reset_magic = 0;
    printf("PEER q2 lead after_reset=%d\n", q2_after_reset);
    int64_t q2_first_join_us = 0;
    bool q2_espnow_done = q2_after_reset;
#endif
#ifdef C3_PEER_S1
    static RTC_NOINIT_ATTR uint32_t s1_reset_magic;
    bool s1_after_reset = s1_reset_magic == 0xc3a5e6f7u;
    s1_reset_magic = 0;
    printf("PEER s1 after_reset=%d\n", s1_after_reset);
    int64_t s1_first_join_us = 0;
    bool s1_ps = false;
#endif
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(C3_PEER_TX_DBM * 4));
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("PEER relay started power_qdbm=%d\n", power);
    static const uint8_t relay[6] = {C3_PEER_RELAY_MAC_BYTES};
    static uint8_t frame[14 + 64];
    memcpy(frame, relay, 6);
    memcpy(frame + 6, sta_mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    unsigned sent = 0, ticks = 0;
    for (;;) {
        if (!relay_up) {
            esp_wifi_connect();
            vTaskDelay(pdMS_TO_TICKS(3000));
            continue;
        }
#ifdef C3_PEER_Q2_LEAD
        if (q2_first_join_us == 0)
            q2_first_join_us = esp_timer_get_time();
        int64_t since = esp_timer_get_time() - q2_first_join_us;
        if (!q2_espnow_done && since > 5000000) {
            static const uint8_t ap[6] = {C3_PEER_TARGET_AP_MAC_BYTES};
            esp_now_init();
            esp_now_peer_info_t p = {.ifidx = WIFI_IF_STA};
            memcpy(p.peer_addr, ap, 6);
            esp_now_add_peer(&p);
            unsigned ok = 0;
            for (int i = 0; i < 10; i++) {
                ok += esp_now_send(ap, (const uint8_t *)"c3-q2-espnow", 13) == ESP_OK;
                vTaskDelay(pdMS_TO_TICKS(100));
            }
            esp_now_deinit();
            printf("PEER q2 espnow sent=%u\n", ok);
            q2_espnow_done = true;
        }
        if (!q2_after_reset && since > 75000000) {
            printf("PEER q2 reset without deauth\n");
            fflush(stdout);
            vTaskDelay(pdMS_TO_TICKS(200));
            q2_reset_magic = 0xc3a4e5f6u;
            esp_rom_software_reset_system();
        }
        memcpy(frame, (ticks % 5 == 4) ? (const uint8_t *)"\xff\xff\xff\xff\xff\xff" : relay, 6);
#endif
#ifdef C3_PEER_S1
        if (s1_first_join_us == 0)
            s1_first_join_us = esp_timer_get_time();
        int64_t s1_since = esp_timer_get_time() - s1_first_join_us;
        if (!s1_ps && s1_since > 10000000) {
            printf("PEER s1 ps max modem err=0x%x\n", (unsigned)esp_wifi_set_ps(WIFI_PS_MAX_MODEM));
            s1_ps = true;
        }
        if (!s1_after_reset && s1_since > 45000000) {
            printf("PEER s1 reset without deauth\n");
            fflush(stdout);
            vTaskDelay(pdMS_TO_TICKS(200));
            s1_reset_magic = 0xc3a5e6f7u;
            esp_rom_software_reset_system();
        }
        vTaskDelay(pdMS_TO_TICKS(200));
        if (++ticks % 50 == 0)
            printf("PEER s1 joins=%u drops=%u\n", relay_joins, relay_drops);
        continue;  /* S1: the station sends nothing */
#endif
        sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, sizeof frame) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(200));
        if (++ticks % 50 == 0)
            printf("PEER relay sent=%u joins=%u drops=%u\n", sent, relay_joins, relay_drops);
    }
}
#endif

#ifdef C3_PEER_OWE_OPEN
// Scenario z9 (n80-triage Q4): an open SoftAP on the rig channel whose beacons and probe responses carry a standard
// OWE Transition Mode element (Wi-Fi Alliance OUI 50:6F:9A, type 0x1C: BSSID, SSID length, SSID) naming the rig's
// OWE BSS. Nobody needs to send data; the board only joins.
static void owe_open_main(void)
{
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    const uint8_t ap_mac[6] = {C3_PEER_AP_MAC_BYTES};
    ESP_ERROR_CHECK(esp_wifi_set_mac(WIFI_IF_AP, ap_mac));
    wifi_config_t ap = {.ap = {.ssid = C3_PEER_SSID, .ssid_len = sizeof C3_PEER_SSID - 1, .channel = C3_PEER_CHANNEL,
                               .authmode = WIFI_AUTH_OPEN, .max_connection = 1}};
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(C3_PEER_TX_DBM * 4));
    static uint8_t buf[sizeof(vendor_ie_data_t) + 6 + 1 + 32];
    vendor_ie_data_t *ie = (vendor_ie_data_t *)buf;
    static const uint8_t owe_bssid[6] = {C3_PEER_OWE_BSSID_BYTES};
    const size_t ssid_len = sizeof C3_PEER_ROUTER_SSID - 1;
    ie->element_id = WIFI_VENDOR_IE_ELEMENT_ID;
    ie->vendor_oui[0] = 0x50;
    ie->vendor_oui[1] = 0x6f;
    ie->vendor_oui[2] = 0x9a;
    ie->vendor_oui_type = 0x1c;
    memcpy(ie->payload, owe_bssid, 6);
    ie->payload[6] = (uint8_t)ssid_len;
    memcpy(ie->payload + 7, C3_PEER_ROUTER_SSID, ssid_len);
    ie->length = (uint8_t)(4 + 6 + 1 + ssid_len);
    printf("PEER owe beacon ie err=0x%x\n", (unsigned)esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_BEACON, WIFI_VND_IE_ID_0, ie));
    printf("PEER owe probe resp ie err=0x%x\n", (unsigned)esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_PROBE_RESP, WIFI_VND_IE_ID_0, ie));
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("PEER owe open ap started power_qdbm=%d\n", power);
    for (;;)
        vTaskDelay(pdMS_TO_TICKS(30000));
}
#endif

void app_main(void)
{
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
#ifdef C3_PEER_MESH
    ESP_ERROR_CHECK(esp_wifi_start());
    mesh_main();
#endif
#ifdef C3_PEER_STA_RELAY
    relay_main();
#endif
#ifdef C3_PEER_OWE_OPEN
    owe_open_main();
#endif
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    const uint8_t ap_mac[6] = {C3_PEER_AP_MAC_BYTES}, sta_mac[6] = {C3_PEER_STA_MAC_BYTES};
    ESP_ERROR_CHECK(esp_wifi_set_mac(WIFI_IF_AP, ap_mac));
    ESP_ERROR_CHECK(esp_wifi_set_mac(WIFI_IF_STA, sta_mac));
    wifi_config_t ap = {
        .ap = {
            .ssid = C3_PEER_SSID,
            .ssid_len = sizeof C3_PEER_SSID - 1,
            .channel = C3_PEER_CHANNEL,
            .authmode = WIFI_AUTH_WPA2_PSK,
            .ssid_hidden = 1,
            .max_connection = 1,
            .ftm_responder = true,
        },
    };
    for (unsigned i = 0; i < 4; i++) {  // nobody joins this SoftAP
        snprintf((char *)ap.ap.password + 8 * i, 9, "%08lx", (unsigned long)esp_random());
    }
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(C3_PEER_TX_DBM * 4));
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);

    inbox = xQueueCreate(8, sizeof(message_t));
    ESP_ERROR_CHECK(esp_now_init());
    ESP_ERROR_CHECK(esp_now_register_recv_cb(on_recv));
    ESP_ERROR_CHECK(esp_now_register_send_cb(on_sent));
    ESP_ERROR_CHECK(esp_now_set_pmk(pmk));
    set_peer(false);
    uint8_t primary;
    wifi_second_chan_t secondary;
    esp_wifi_get_channel(&primary, &secondary);
    printf("PEER ready channel=%u ap=" MACSTR " sta=" MACSTR " board=" MACSTR " power=%d\n", primary,
           MAC2STR(ap_mac), MAC2STR(sta_mac), MAC2STR(board), power);

    message_t message;
    for (;;) {
        if (xQueueReceive(inbox, &message, pdMS_TO_TICKS(30000)) != pdTRUE) {
            printf("PEER idle\n");
            continue;
        }
        message.text[message.len] = 0;
        printf("PEER got %s\n", message.text);
        if (strcmp(message.text, "c3n hello") == 0) {
            set_peer(false);
            reply("c3n hello-ack");
        } else if (strcmp(message.text, "c3n encrypt") == 0) {
            reply("c3n encrypt-ack");
            set_peer(true);
        } else if (strcmp(message.text, "c3n secret") == 0) {
            reply("c3n secret-ack");
        } else if (strcmp(message.text, "c3n bye") == 0) {
            reply("c3n bye-ack");
            set_peer(false);
        }
    }
}
