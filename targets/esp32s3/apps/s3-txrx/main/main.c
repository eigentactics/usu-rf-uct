/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/event_groups.h"
#include "esp_chip_info.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "lwip/inet.h"

#define TEST_SSID     "s3prime-ap"
#define TEST_PASS     "s3prime12345"
#define TEST_CHANNEL  6
#define TEST_PORT     4242
#define TX_POWER_QDBM 32  /* 8.00 dBm (<= 10 dBm) */

static EventGroupHandle_t s_ev;
#define EV_GOT_IP   BIT0
#define EV_STA_CONN BIT1

static esp_ip4_addr_t s_sta_ip;

static void event_handler(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT) {
        if (id == WIFI_EVENT_AP_STACONNECTED) {
            wifi_event_ap_staconnected_t *e = (wifi_event_ap_staconnected_t *)data;
            printf("TXRX AP: STA connected " MACSTR " aid=%d\n", MAC2STR(e->mac), e->aid);
            xEventGroupSetBits(s_ev, EV_STA_CONN);
        } else if (id == WIFI_EVENT_AP_STADISCONNECTED) {
            wifi_event_ap_stadisconnected_t *e = (wifi_event_ap_stadisconnected_t *)data;
            printf("TXRX AP: STA disconnected " MACSTR " reason=%d\n", MAC2STR(e->mac), e->reason);
        } else if (id == WIFI_EVENT_STA_START) {
            esp_wifi_connect();
        } else if (id == WIFI_EVENT_STA_CONNECTED) {
            wifi_event_sta_connected_t *e = (wifi_event_sta_connected_t *)data;
            printf("TXRX STA: associated bssid=" MACSTR " ch=%u auth=%u\n",
                   MAC2STR(e->bssid), e->channel, e->authmode);
        } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
            wifi_event_sta_disconnected_t *e = (wifi_event_sta_disconnected_t *)data;
            printf("TXRX STA: disconnected reason=%d, retrying...\n", e->reason);
            vTaskDelay(pdMS_TO_TICKS(500));
            esp_wifi_connect();
        }
    } else if (base == IP_EVENT) {
        if (id == IP_EVENT_STA_GOT_IP) {
            ip_event_got_ip_t *e = (ip_event_got_ip_t *)data;
            s_sta_ip = e->ip_info.ip;
            printf("TXRX STA: got_ip=" IPSTR " gw=" IPSTR "\n",
                   IP2STR(&e->ip_info.ip), IP2STR(&e->ip_info.gw));
            xEventGroupSetBits(s_ev, EV_GOT_IP);
        } else if (id == IP_EVENT_AP_STAIPASSIGNED) {
            ip_event_ap_staipassigned_t *e = (ip_event_ap_staipassigned_t *)data;
            printf("TXRX AP: assigned_ip=" IPSTR " to " MACSTR "\n",
                   IP2STR(&e->ip), MAC2STR(e->mac));
        }
    }
}

static void run_ap(void)
{
    esp_netif_create_default_wifi_ap();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));

    wifi_config_t ap_cfg = {0};
    strcpy((char *)ap_cfg.ap.ssid, TEST_SSID);
    strcpy((char *)ap_cfg.ap.password, TEST_PASS);
    ap_cfg.ap.ssid_len = strlen(TEST_SSID);
    ap_cfg.ap.channel = TEST_CHANNEL;
    ap_cfg.ap.max_connection = 4;
    ap_cfg.ap.authmode = WIFI_AUTH_WPA2_PSK;

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(TX_POWER_QDBM));

    int8_t pwr = 0;
    esp_wifi_get_max_tx_power(&pwr);
    printf("TXRX AP: started ssid=%s ch=%d tx_power_qdbm=%d (%.2f dBm)\n",
           TEST_SSID, TEST_CHANNEL, pwr, pwr * 0.25f);

    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    struct sockaddr_in bind_addr = {
        .sin_family = AF_INET,
        .sin_port = htons(TEST_PORT),
        .sin_addr.s_addr = htonl(INADDR_ANY),
    };
    bind(sock, (struct sockaddr *)&bind_addr, sizeof(bind_addr));
    printf("TXRX AP: UDP echo server listening on port %d\n", TEST_PORT);

    static uint8_t buf[1500];
    uint32_t echoed = 0;
    while (1) {
        struct sockaddr_in peer = {0};
        socklen_t plen = sizeof(peer);
        int n = recvfrom(sock, buf, sizeof(buf), 0, (struct sockaddr *)&peer, &plen);
        if (n > 0) {
            sendto(sock, buf, n, 0, (struct sockaddr *)&peer, plen);
            echoed++;
            if (echoed <= 3 || echoed % 5 == 0) {
                wifi_sta_list_t sl = {0};
                esp_wifi_ap_get_sta_list(&sl);
                int rssi = sl.num > 0 ? sl.sta[0].rssi : 0;
                printf("TXRX AP: echoed pkt #%" PRIu32 " len=%d from %s:%u sta_rssi=%d\n",
                       echoed, n, inet_ntoa(peer.sin_addr), ntohs(peer.sin_port), rssi);
            }
        }
    }
}

static void run_sta(void)
{
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));

    wifi_config_t sta_cfg = {0};
    strcpy((char *)sta_cfg.sta.ssid, TEST_SSID);
    strcpy((char *)sta_cfg.sta.password, TEST_PASS);
    sta_cfg.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(TX_POWER_QDBM));

    int8_t pwr = 0;
    esp_wifi_get_max_tx_power(&pwr);
    printf("TXRX STA: started target=%s tx_power_qdbm=%d (%.2f dBm)\n",
           TEST_SSID, pwr, pwr * 0.25f);

    EventBits_t bits = xEventGroupWaitBits(s_ev, EV_GOT_IP, pdFALSE, pdTRUE, pdMS_TO_TICKS(15000));
    if (!(bits & EV_GOT_IP)) {
        printf("TXRX STA: FAIL timeout waiting for DHCP IP\n");
        return;
    }

    wifi_ap_record_t ap = {0};
    esp_wifi_sta_get_ap_info(&ap);
    printf("TXRX STA: link bssid=" MACSTR " ch=%u rssi=%d auth=%d\n",
           MAC2STR(ap.bssid), ap.primary, ap.rssi, ap.authmode);

    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    struct timeval tv = { .tv_sec = 2, .tv_usec = 0 };
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));

    struct sockaddr_in dst = {
        .sin_family = AF_INET,
        .sin_port = htons(TEST_PORT),
    };
    inet_aton("192.168.4.1", &dst.sin_addr);

    static uint8_t txbuf[1024];
    static uint8_t rxbuf[1500];
    int total = 20, ok = 0, bad_data = 0, timeouts = 0;
    int64_t rtt_min = 999999999, rtt_max = 0, rtt_sum = 0;

    for (int i = 0; i < total; i++) {
        int len = (i < 10) ? 64 : 1024;
        for (int j = 0; j < len; j++) {
            txbuf[j] = (uint8_t)((i * 37 + j * 13 + 0x5a) & 0xff);
        }
        txbuf[0] = (uint8_t)i;
        int64_t t0 = esp_timer_get_time();
        int sent = sendto(sock, txbuf, len, 0, (struct sockaddr *)&dst, sizeof(dst));
        int recvd = recvfrom(sock, rxbuf, sizeof(rxbuf), 0, NULL, NULL);
        int64_t rtt = esp_timer_get_time() - t0;
        if (sent != len || recvd != len) {
            timeouts++;
            printf("TXRX STA: pkt %02d len=%d TIMEOUT/SHORT (sent=%d recvd=%d)\n", i, len, sent, recvd);
        } else if (memcmp(txbuf, rxbuf, len) != 0) {
            bad_data++;
            printf("TXRX STA: pkt %02d len=%d CORRUPT\n", i, len);
        } else {
            ok++;
            if (rtt < rtt_min) rtt_min = rtt;
            if (rtt > rtt_max) rtt_max = rtt;
            rtt_sum += rtt;
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }

    esp_wifi_sta_get_ap_info(&ap);
    printf("TXRX STA: SUMMARY ok=%d/%d timeouts=%d corrupt=%d rtt_us=%" PRId64 "/%" PRId64 "/%" PRId64 " rssi=%d\n",
           ok, total, timeouts, bad_data,
           ok ? rtt_min : 0, ok ? (rtt_sum / ok) : 0, ok ? rtt_max : 0, ap.rssi);
    printf("TXRX STA: %s\n", (ok == total) ? "PASS" : "FAIL");
    close(sock);
}

#if CONFIG_TXRX_RIG_MODE
/*
 * boardq rig mode (Kconfig TXRX_RIG_*, written by ../rig-build.sh from the rig's rig-env).
 * One board against the rig's host test AP: scan the rig channel for the AP's BSSID, associate
 * in HT20, hold the link for 10 s, disconnect, scan again. capture-passive-pair.py waits for
 * the final status line; any check that fails prints "=== diagnostic failed ===" instead.
 */
#if CONFIG_TXRX_RIG_CHANNEL == 11
#error "channel 11 is the production mesh; rigs never use it"
#endif

#define RIG_EV_CONNECTED    BIT2
#define RIG_EV_DISCONNECTED BIT3

static volatile int s_rig_disconnects;
static volatile int s_rig_last_reason;
static wifi_event_sta_connected_t s_rig_conn;

static void rig_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base != WIFI_EVENT) {
        return;
    }
    if (id == WIFI_EVENT_STA_CONNECTED) {
        s_rig_conn = *(wifi_event_sta_connected_t *)data;
        printf("RIG STA connected bssid=" MACSTR " ch=%u auth=%u aid=%u\n",
               MAC2STR(s_rig_conn.bssid), s_rig_conn.channel, s_rig_conn.authmode, s_rig_conn.aid);
        xEventGroupClearBits(s_ev, RIG_EV_DISCONNECTED);
        xEventGroupSetBits(s_ev, RIG_EV_CONNECTED);
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_event_sta_disconnected_t *e = (wifi_event_sta_disconnected_t *)data;
        s_rig_disconnects++;
        s_rig_last_reason = e->reason;
        printf("RIG STA disconnected reason=%d rssi=%d\n", e->reason, e->rssi);
        xEventGroupClearBits(s_ev, RIG_EV_CONNECTED);
        xEventGroupSetBits(s_ev, RIG_EV_DISCONNECTED);
    }
}

static void rig_fail(const char *why)
{
    printf("RIG FAIL %s\n", why);
    printf("=== diagnostic failed ===\n");
}

/* Scan the rig channel (up to three tries) until the AP's BSSID appears exactly once. */
static bool rig_scan(const uint8_t bssid[6], int pass, wifi_ap_record_t *found)
{
    wifi_scan_config_t scan = {
        .channel = CONFIG_TXRX_RIG_CHANNEL,
        .show_hidden = false,
        .scan_type = WIFI_SCAN_TYPE_ACTIVE,
        .scan_time.active = { .min = 120, .max = 300 },
    };
    for (int attempt = 1; attempt <= 3; attempt++) {
        esp_err_t err = esp_wifi_scan_start(&scan, true);
        if (err != ESP_OK) {
            printf("RIG SCAN pass=%d attempt=%d error=%s\n", pass, attempt, esp_err_to_name(err));
            vTaskDelay(pdMS_TO_TICKS(500));
            continue;
        }
        uint16_t count = 0;
        esp_wifi_scan_get_ap_num(&count);
        wifi_ap_record_t *records = calloc(count ? count : 1, sizeof(*records));
        if (!records) {
            esp_wifi_clear_ap_list();
            return false;
        }
        uint16_t got = count;
        esp_wifi_scan_get_ap_records(&got, records);
        int matches = 0;
        for (int i = 0; i < got; i++) {
            if (memcmp(records[i].bssid, bssid, 6) == 0) {
                matches++;
                *found = records[i];
            }
        }
        free(records);
        printf("RIG SCAN pass=%d attempt=%d channel=%d records=%u target_records=%d\n",
               pass, attempt, CONFIG_TXRX_RIG_CHANNEL, got, matches);
        if (matches == 1) {
            printf("RIG SCAN target ssid=%s ch=%u second=%d rssi=%d auth=%d pairwise=%d group=%d "
                   "11b=%d 11g=%d 11n=%d\n",
                   (const char *)found->ssid, found->primary, found->second, found->rssi,
                   found->authmode, found->pairwise_cipher, found->group_cipher,
                   found->phy_11b, found->phy_11g, found->phy_11n);
            return true;
        }
        if (matches > 1) {
            return false;
        }
    }
    return false;
}

static void run_rig(void)
{
    const bool secured = CONFIG_TXRX_RIG_PSK[0] != '\0';
    const wifi_auth_mode_t want_auth = secured ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    printf("=== ESP32-S3 rig diagnostic ===\n");
    printf("RIG name=%s ssid=%s bssid=%s channel=%d security=%s\n", CONFIG_TXRX_RIG_NAME,
           CONFIG_TXRX_RIG_SSID, CONFIG_TXRX_RIG_BSSID, CONFIG_TXRX_RIG_CHANNEL,
           secured ? "wpa2-psk" : "open");
    uint8_t bssid[6];
    if (sscanf(CONFIG_TXRX_RIG_BSSID, "%hhx:%hhx:%hhx:%hhx:%hhx:%hhx", &bssid[0], &bssid[1], &bssid[2],
               &bssid[3], &bssid[4], &bssid[5]) != 6) {
        rig_fail("bad CONFIG_TXRX_RIG_BSSID");
        return;
    }

    esp_netif_create_default_wifi_sta();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW20));

    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("RIG tx_power_qdbm=%d (%.2f dBm)\n", power, power * 0.25f);
    if (power > 40) {
        rig_fail("max TX power above 10 dBm");
        return;
    }

    wifi_ap_record_t ap = {0};
    if (!rig_scan(bssid, 1, &ap)) {
        rig_fail("rig AP not found exactly once on its channel");
        return;
    }
    if (strcmp((const char *)ap.ssid, CONFIG_TXRX_RIG_SSID) != 0 || ap.primary != CONFIG_TXRX_RIG_CHANNEL ||
        ap.authmode != want_auth) {
        rig_fail("rig AP's SSID, channel or security differs from the rig's");
        return;
    }

    wifi_config_t sta = {0};
    strlcpy((char *)sta.sta.ssid, CONFIG_TXRX_RIG_SSID, sizeof(sta.sta.ssid));
    strlcpy((char *)sta.sta.password, CONFIG_TXRX_RIG_PSK, sizeof(sta.sta.password));
    sta.sta.bssid_set = true;
    memcpy(sta.sta.bssid, bssid, 6);
    sta.sta.channel = CONFIG_TXRX_RIG_CHANNEL;
    sta.sta.threshold.authmode = want_auth;
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta));

    int64_t t0 = esp_timer_get_time();
    bool connected = false;
    int attempt;
    for (attempt = 1; attempt <= 3 && !connected; attempt++) {
        xEventGroupClearBits(s_ev, RIG_EV_CONNECTED | RIG_EV_DISCONNECTED);
        esp_wifi_connect();
        EventBits_t bits = xEventGroupWaitBits(s_ev, RIG_EV_CONNECTED | RIG_EV_DISCONNECTED, pdFALSE, pdFALSE,
                                               pdMS_TO_TICKS(15000));
        connected = bits & RIG_EV_CONNECTED;
        if (!connected) {
            printf("RIG CONNECT attempt=%d failed reason=%d\n", attempt, s_rig_last_reason);
            vTaskDelay(pdMS_TO_TICKS(1000));
        }
    }
    if (!connected) {
        rig_fail("no association in three attempts");
        return;
    }
    printf("RIG CONNECT attempts=%d ms=%" PRId64 "\n", attempt - 1, (esp_timer_get_time() - t0) / 1000);
    if (memcmp(s_rig_conn.bssid, bssid, 6) != 0 || s_rig_conn.channel != CONFIG_TXRX_RIG_CHANNEL ||
        s_rig_conn.authmode != want_auth) {
        rig_fail("associated with another BSSID, channel or security");
        return;
    }
    wifi_bandwidth_t bw = WIFI_BW40;
    esp_wifi_get_bandwidth(WIFI_IF_STA, &bw);
    wifi_ap_record_t link = {0};
    esp_wifi_sta_get_ap_info(&link);
    printf("RIG LINK bw=%s second=%d rssi=%d 11n=%d\n", bw == WIFI_BW20 ? "HT20" : "not-HT20", link.second,
           link.rssi, link.phy_11n);
    if (bw != WIFI_BW20 || link.second != WIFI_SECOND_CHAN_NONE) {
        rig_fail("link is not HT20");
        return;
    }

    /* Hold the link: a drop here means beacons or keepalives were lost for seconds. */
    int disconnects = s_rig_disconnects;
    for (int i = 1; i <= 5; i++) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        if (s_rig_disconnects != disconnects) {
            rig_fail("link dropped while holding it");
            return;
        }
        esp_wifi_sta_get_ap_info(&link);
        printf("RIG HOLD t=%ds rssi=%d\n", i * 2, link.rssi);
    }

    xEventGroupClearBits(s_ev, RIG_EV_DISCONNECTED);
    esp_wifi_disconnect();
    if (!(xEventGroupWaitBits(s_ev, RIG_EV_DISCONNECTED, pdFALSE, pdFALSE, pdMS_TO_TICKS(5000)) &
          RIG_EV_DISCONNECTED)) {
        rig_fail("no disconnected event after esp_wifi_disconnect");
        return;
    }
    printf("RIG DISCONNECT reason=%d\n", s_rig_last_reason);
    if (!rig_scan(bssid, 2, &ap)) {
        rig_fail("rig AP not found again after disconnecting");
        return;
    }
    esp_wifi_stop();
    printf("RIG PASS\n");
    printf("=== diagnostic finished without test errors ===\n");
}
#endif

void app_main(void)
{
    vTaskDelay(pdMS_TO_TICKS(1500));
    uint8_t mac[6] = {0};
    esp_efuse_mac_get_default(mac);
    bool is_ap = (mac[0] == 0xe0 && mac[1] == 0x72 && mac[2] == 0xa1);
    printf("TXRX BOOT mac=" MACSTR " role=%s\n", MAC2STR(mac), is_ap ? "AP" : "STA");

    s_ev = xEventGroupCreate();
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
#if CONFIG_TXRX_RIG_MODE
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &rig_event_handler, NULL));
    run_rig();
    for (;;) {
        vTaskDelay(portMAX_DELAY);  /* radio stopped; capture-passive-pair has its line */
    }
#endif
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &event_handler, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, ESP_EVENT_ANY_ID, &event_handler, NULL));

    if (is_ap) {
        run_ap();
    } else {
        run_sta();
    }
}
