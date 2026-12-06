/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 *
 * C3 reach workloads (C3_REACH_WORKLOADS, evidence/c3-reach-02): Wi-Fi depth for libpp and libphy
 * reach, run after the candidate phases while the board is associated to the rig's own AP.
 *
 *   power save   minimum- and maximum-modem sleep held long enough for beacon tracking and
 *                beacon-offset learning, with host traffic arriving while the board sleeps
 *                (TIM, wake, PS-Poll / null data) and uplink traffic sent from sleep;
 *   TX power     stepped down from the 10 dBm cap with uplink bursts at each step; the quantised
 *                read-back is compared with retail;
 *   fixed rates  uplink bursts at fixed legacy, 11b and HT rates (rate tables and rate control);
 *   channels     receive-only: per-channel passive scans of channels 2-6 while associated, and
 *                RX-only channel changes while disconnected, only in STA mode (checked before and
 *                after every change; APSTA would move the SoftAP's beacons). Every transmission
 *                stays on the rig's channel; channel 11 is never visited;
 *   restart      esp_wifi_stop / esp_wifi_start (PHY disable and enable, partial calibration),
 *                then reconnect.
 *
 * "CAND reach ..." lines carry results both stacks must agree on (verify-candidate-workloads.py
 * compares them with retail line by line); "CANDINFO reach ..." lines carry RF-dependent counts.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "esp_check.h"
#include "esp_event.h"
#include "esp_private/wifi.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define REACH_CHECK(call, what) do { esp_err_t reach_err = (call); \
        printf("CAND reach %s err=0x%x\n", what, (unsigned)reach_err); \
        ESP_RETURN_ON_ERROR(reach_err, "reach", "%s", what); } while (0)
/* Steps whose return code is compared, but whose failure must not end the run. */
#define REACH_SOFT(call, what) do { esp_err_t reach_err = (call); \
        printf("CAND reach %s err=0x%x\n", what, (unsigned)reach_err); } while (0)

static volatile bool reach_connected, reach_disconnected;

static void reach_on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    if (id == WIFI_EVENT_STA_CONNECTED) {
        reach_connected = true;
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        reach_disconnected = true;
    }
}

static bool reach_wait(volatile bool *flag, unsigned tenths)
{
    for (unsigned i = 0; i < tenths && !*flag; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return *flag;
}

static void reach_host(const char *action, const uint8_t mac[6], unsigned seconds)
{
    printf("CANDHOST %s peer=%02x:%02x:%02x:%02x:%02x:%02x seconds=%u\n", action,
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5], seconds);
}

/* Data frames to the rig AP (local experimental EtherType 0x88b5), paced over about `ms`. */
static unsigned reach_uplink(const uint8_t ap[6], const uint8_t mac[6], unsigned count, unsigned ms, uint16_t len)
{
    static uint8_t frame[14 + 1200];
    if (len > sizeof frame - 14) {
        len = sizeof frame - 14;
    }
    memcpy(frame, ap, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    memcpy(frame + 14, "c3-reach-02", 11);
    unsigned sent = 0;
    TickType_t start = xTaskGetTickCount();
    for (unsigned i = 0; i < count; i++) {
        sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, (uint16_t)(14 + len)) == 0;
        if (i % 4 == 3) {
            vTaskDelay(1);
        }
        if (xTaskGetTickCount() - start > pdMS_TO_TICKS(ms)) {
            break;
        }
    }
    return sent;
}

static esp_err_t reach_reconnect(const char *what)
{
    reach_connected = false;
    REACH_CHECK(esp_wifi_connect(), what);
    bool ok = reach_wait(&reach_connected, 150);
    printf("CAND reach %s connected=%d\n", what, ok);
    ESP_RETURN_ON_FALSE(ok, ESP_FAIL, "reach", "%s: no reconnect", what);
    vTaskDelay(pdMS_TO_TICKS(500));
    return ESP_OK;
}

static esp_err_t reach_power_save(const uint8_t ap[6], const uint8_t mac[6])
{
    static const struct {
        wifi_ps_type_t type;
        const char *name;
    } modes[] = {{WIFI_PS_MIN_MODEM, "min-modem"}, {WIFI_PS_MAX_MODEM, "max-modem"}};
    for (unsigned m = 0; m < sizeof modes / sizeof modes[0]; m++) {
        char what[48];
        snprintf(what, sizeof what, "ps %s", modes[m].name);
        REACH_CHECK(esp_wifi_set_ps(modes[m].type), what);
        wifi_ps_type_t got = WIFI_PS_NONE;
        REACH_CHECK(esp_wifi_get_ps(&got), "ps get");
        printf("CAND reach ps %s mode=%d\n", modes[m].name, got);
        /* Idle: beacon and DTIM tracking, beacon-offset learning. */
        vTaskDelay(pdMS_TO_TICKS(7000));
        int rssi = 0;
        esp_err_t rssi_err = esp_wifi_sta_get_rssi(&rssi);
        printf("CAND reach ps %s rssi err=0x%x\n", modes[m].name, (unsigned)rssi_err);
        /* Downlink while asleep: the AP buffers, sets the TIM bit, the board wakes to fetch. */
        reach_host("traffic", mac, 3);
        vTaskDelay(pdMS_TO_TICKS(4000));
        /* Uplink from sleep: wake for TX, then fall back to sleep. */
        unsigned up = reach_uplink(ap, mac, 300, 2000, 600);
        vTaskDelay(pdMS_TO_TICKS(3000));
        printf("CANDINFO reach ps %s uplink=%u rssi=%d\n", modes[m].name, up, rssi);
    }
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "ps none");
    return ESP_OK;
}

static esp_err_t reach_tx_power(const uint8_t ap[6], const uint8_t mac[6])
{
    /* Quarter-dBm units; 40 is the 10 dBm cap, never exceeded. */
    static const int8_t steps[] = {40, 34, 28, 20, 8, 40};
    for (unsigned i = 0; i < sizeof steps; i++) {
        char what[32];
        snprintf(what, sizeof what, "txpower set %d", steps[i]);
        REACH_CHECK(esp_wifi_set_max_tx_power(steps[i]), what);
        int8_t got = 0;
        REACH_CHECK(esp_wifi_get_max_tx_power(&got), "txpower get");
        printf("CAND reach txpower %d readback=%d\n", steps[i], got);
        unsigned up = reach_uplink(ap, mac, 150, 800, 1000);
        printf("CANDINFO reach txpower %d uplink=%u\n", steps[i], up);
    }
    return ESP_OK;
}

static esp_err_t reach_fixed_rates(const uint8_t ap[6], const uint8_t mac[6])
{
    static const struct {
        wifi_phy_rate_t rate;
        const char *name;
    } rates[] = {
        {WIFI_PHY_RATE_1M_L, "1M-L"}, {WIFI_PHY_RATE_11M_L, "11M-L"}, {WIFI_PHY_RATE_6M, "6M"},
        {WIFI_PHY_RATE_54M, "54M"}, {WIFI_PHY_RATE_MCS0_LGI, "MCS0-LGI"}, {WIFI_PHY_RATE_MCS7_SGI, "MCS7-SGI"},
    };
    for (unsigned i = 0; i < sizeof rates / sizeof rates[0]; i++) {
        char what[40];
        snprintf(what, sizeof what, "fixrate %s", rates[i].name);
        REACH_SOFT(esp_wifi_internal_set_fix_rate(WIFI_IF_STA, true, rates[i].rate), what);
        unsigned up = reach_uplink(ap, mac, 120, 700, 800);
        printf("CANDINFO reach fixrate %s uplink=%u\n", rates[i].name, up);
    }
    REACH_SOFT(esp_wifi_internal_set_fix_rate(WIFI_IF_STA, false, WIFI_PHY_RATE_MCS0_LGI), "fixrate off");
    /* Rate control again from its own state: a burst after the fixed rates. */
    unsigned up = reach_uplink(ap, mac, 400, 2500, 1200);
    printf("CANDINFO reach adaptive uplink=%u\n", up);
    return ESP_OK;
}

/* Channel changes are only safe as a station: in APSTA the SoftAP follows the station's channel
 * and would beacon off the rig channel. Fail the phase unless the mode is STA. */
static esp_err_t reach_require_sta(const char *when)
{
    wifi_mode_t mode = WIFI_MODE_NULL;
    REACH_CHECK(esp_wifi_get_mode(&mode), "get mode");
    printf("CAND reach mode %s=%d\n", when, mode);
    ESP_RETURN_ON_FALSE(mode == WIFI_MODE_STA, ESP_FAIL, "reach", "mode %d is not STA %s", mode, when);
    return ESP_OK;
}

static esp_err_t reach_channels(void)
{
    ESP_RETURN_ON_ERROR(reach_require_sta("before channels"), "reach", "mode");
    /* Passive, per-channel scans while associated: off-channel receive and return home. */
    unsigned seen = 0;
    for (uint8_t ch = 2; ch <= 6; ch++) {
        wifi_scan_config_t scan = {.channel = ch, .scan_type = WIFI_SCAN_TYPE_PASSIVE,
                                   .scan_time.passive = 120};
        char what[32];
        snprintf(what, sizeof what, "passive scan %u", ch);
        REACH_CHECK(esp_wifi_scan_start(&scan, true), what);
        uint16_t n = 0;
        esp_wifi_scan_get_ap_num(&n);
        seen += n;
        REACH_CHECK(esp_wifi_clear_ap_list(), "clear ap list");
    }
    printf("CANDINFO reach passive scans seen=%u\n", seen);

    /* Receive-only channel changes while disconnected: nothing is transmitted off the rig channel. */
    reach_disconnected = false;
    REACH_CHECK(esp_wifi_disconnect(), "disconnect for channels");
    bool down = reach_wait(&reach_disconnected, 50);
    printf("CAND reach disconnected=%d\n", down);
    static const uint8_t channels[] = {2, 3, 4, 5, 6, C3_SCAN_CHANNEL};
    for (unsigned i = 0; i < sizeof channels; i++) {
        char what[32];
        snprintf(what, sizeof what, "set channel %u", channels[i]);
        REACH_SOFT(esp_wifi_set_channel(channels[i], WIFI_SECOND_CHAN_NONE), what);
        vTaskDelay(pdMS_TO_TICKS(250));
        uint8_t primary = 0;
        wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
        esp_wifi_get_channel(&primary, &second);
        printf("CAND reach channel %u now=%u\n", channels[i], primary);
        ESP_RETURN_ON_ERROR(reach_require_sta("during channels"), "reach", "mode");
    }
    return reach_reconnect("reconnect after channels");
}

static esp_err_t reach_restart(void)
{
    REACH_CHECK(esp_wifi_stop(), "wifi stop");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_start(), "wifi start");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_max_tx_power(40), "txpower cap after restart");
    return reach_reconnect("reconnect after restart");
}

esp_err_t reach_sta_workloads(const wifi_config_t *station)
{
    const uint8_t *ap = station->sta.bssid;
    uint8_t mac[6];
    REACH_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "sta mac");
    REACH_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, reach_on_event, NULL), "connected handler");
    REACH_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, reach_on_event, NULL), "disconnected handler");
    esp_err_t err = reach_power_save(ap, mac);
    if (err == ESP_OK) {
        err = reach_tx_power(ap, mac);
    }
    if (err == ESP_OK) {
        err = reach_fixed_rates(ap, mac);
    }
    if (err == ESP_OK) {
        err = reach_channels();
    }
    if (err == ESP_OK) {
        err = reach_restart();
    }
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, reach_on_event);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, reach_on_event);
    ESP_RETURN_ON_ERROR(err, "reach", "reach STA workloads");
    puts("CAND reach sta workloads passed");
    return ESP_OK;
}
