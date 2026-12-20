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
 * C3_PS_BCAST_PROBE (opt-in; then only this probe runs): the S3 lane's modem-sleep broadcast
 * defect (our MAC on S3 missed DTIM-buffered broadcast ARP after ~10 s idle in modem sleep, about
 * 45 s of no route; retail never did). Six rounds: 10 s idle in the default minimum-modem sleep,
 * then the host sends broadcast ARP requests (10/s for 2 s, as ARP retries would; who-has between
 * two unused link-local addresses) and the board records
 * the time to the first one it receives (5 s window); then a unicast burst as a control. A seventh
 * round with power save off checks that the board receives these broadcasts at all.
 * Reported as "CANDINFO reach psbcast ..." lines: a miss is counted, not a workload failure.
 *
 * C3_ESPNOW_SWEEP (opt-in; then only this sweep runs): the ESP-NOW API calls the candidates-03
 * exchange never makes (version, callback unregistration, peer exist/get/fetch/num/modify, peer
 * rate config, wake window, user OUI, remain-on-channel and switch-channel TX), with the rig AP's
 * own BSSID as the one peer. Every operation stays on the rig channel: the one switch-channel TX
 * frame goes to the rig AP on C3_SCAN_CHANNEL.
 *
 * C3_LIGHT_SLEEP (opt-in; then only this phase runs; the build enables CONFIG_PM_ENABLE and tickless
 * idle in both images): Wi-Fi with light sleep. Four timer-bounded esp_light_sleep_start() windows of
 * 500 ms while associated in modem sleep, then an 8 s window of automatic light sleep with host
 * traffic. The C3's USB-Serial-JTAG link drops during light sleep, so each window is announced first
 * ("SLEEPWINDOW ms=N": capture-passive-pair reopens the port inside it) and results are logged only
 * after the link is back.
 *
 * "CAND reach ..." lines carry results both stacks must agree on (verify-candidate-workloads.py
 * compares them with retail line by line); "CANDINFO reach ..." lines carry RF-dependent counts.
 */
#include <inttypes.h>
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

/* A reconnect that tolerates one rejected attempt: right after esp_wifi_stop/start, or a beacon pause,
 * the rig AP can still hold the old association and refuse the first authentication (auth -> init),
 * and the station does not retry by itself. Up to three attempts; the attempt count depends on the
 * radio, so it is CANDINFO, and the CAND line carries only the outcome. */
static esp_err_t reach_reconnect_retry(const char *what)
{
    bool ok = false;
    unsigned attempt = 0;
    while (!ok && attempt < 3) {
        attempt++;
        reach_connected = false;
        esp_err_t err = esp_wifi_connect();
        printf("CANDINFO reach %s attempt=%u err=0x%x\n", what, attempt, (unsigned)err);
        ok = reach_wait(&reach_connected, 60);
    }
    printf("CAND reach %s connected=%d\n", what, ok);
    ESP_RETURN_ON_FALSE(ok, ESP_FAIL, "reach", "%s: no reconnect", what);
    vTaskDelay(pdMS_TO_TICKS(500));
    return ESP_OK;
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
#if defined(C3_REACH_HOME_CHANNELS)
    /* Bench radio rule: only channel 6 besides the home channel. */
    for (uint8_t ch = 6; ch <= 6; ch++) {
#else
    for (uint8_t ch = 2; ch <= 6; ch++) {
#endif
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
#if defined(C3_REACH_HOME_CHANNELS)
    static const uint8_t channels[] = {6, C3_SCAN_CHANNEL};
#else
    static const uint8_t channels[] = {2, 3, 4, 5, 6, C3_SCAN_CHANNEL};
#endif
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
    return reach_reconnect_retry("reconnect after restart");
}

#ifdef C3_PS_BCAST_PROBE
static volatile TickType_t bcast_first, ucast_first;
static volatile unsigned bcast_frames, ucast_frames;

static esp_err_t reach_bcast_rxcb(void *buffer, uint16_t len, void *eb)
{
    const uint8_t *frame = buffer;
    if (len >= 14 && ((frame[12] == 0x88 && frame[13] == 0xb5) || (frame[12] == 0x08 && frame[13] == 0x06))) {
        bool bcast = frame[0] == 0xff && frame[1] == 0xff && frame[2] == 0xff &&
                     frame[3] == 0xff && frame[4] == 0xff && frame[5] == 0xff;
        TickType_t now = xTaskGetTickCount();
        if (bcast) {
            if (!bcast_frames++) {
                bcast_first = now;
            }
        } else if (!ucast_frames++) {
            ucast_first = now;
        }
    }
    esp_wifi_internal_free_rx_buffer(eb);
    return ESP_OK;
}

static esp_err_t reach_ps_bcast(const uint8_t mac[6])
{
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "psbcast ps min-modem");
    REACH_CHECK(esp_wifi_internal_reg_rxcb(WIFI_IF_STA, reach_bcast_rxcb), "psbcast rxcb");
    unsigned missed = 0;
    /* Rounds 1-6 in minimum-modem sleep; round 7 with power save off, as a control that the board
     * receives these broadcasts at all. */
    for (unsigned round = 1; round <= 7; round++) {
        if (round == 7) {
            REACH_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "psbcast control ps none");
        }
        vTaskDelay(pdMS_TO_TICKS(10000));
        bcast_frames = ucast_frames = 0;
        TickType_t asked = xTaskGetTickCount();
        reach_host("bcast", mac, 2);
        for (unsigned i = 0; i < 50 && !bcast_frames; i++) {
            vTaskDelay(pdMS_TO_TICKS(100));
        }
        int bcast_ms = bcast_frames ? (int)pdTICKS_TO_MS(bcast_first - asked) : -1;
        missed += round <= 6 && !bcast_frames;
        vTaskDelay(pdMS_TO_TICKS(2500));  /* let the broadcast burst finish */
        unsigned bcast_total = bcast_frames;
        asked = xTaskGetTickCount();
        reach_host("traffic", mac, 1);
        for (unsigned i = 0; i < 50 && !ucast_frames; i++) {
            vTaskDelay(pdMS_TO_TICKS(100));
        }
        int ucast_ms = ucast_frames ? (int)pdTICKS_TO_MS(ucast_first - asked) : -1;
        vTaskDelay(pdMS_TO_TICKS(1500));
        printf("CANDINFO reach psbcast round=%u%s bcast_first_ms=%d bcast_frames=%u ucast_first_ms=%d ucast_frames=%u\n",
               round, round == 7 ? " control-ps-none" : "", bcast_ms, bcast_total, ucast_ms, ucast_frames);
    }
    printf("CANDINFO reach psbcast missed=%u of 6\n", missed);
    REACH_CHECK(esp_wifi_internal_reg_rxcb(WIFI_IF_STA, NULL), "psbcast rxcb off");
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "psbcast ps none");
    return ESP_OK;
}
#endif

#ifdef C3_ESPNOW_SWEEP
#include "esp_now.h"

static void reach_now_sent(const esp_now_send_info_t *info, esp_now_send_status_t status)
{
    (void)info; (void)status;
}

static void reach_now_recv(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    (void)info; (void)data; (void)len;
}

static esp_err_t reach_espnow_sweep(void)
{
    static const uint8_t peer_addr[6] = {C3_AP_BSSID_BYTES};
    static const uint8_t lmk[16] = "c3-reach-lmk-01";
    REACH_CHECK(esp_now_init(), "now init");
    uint32_t version = 0;
    REACH_CHECK(esp_now_get_version(&version), "now version");
    printf("CAND reach now version=%" PRIu32 "\n", version);
    REACH_CHECK(esp_now_register_send_cb(reach_now_sent), "now send cb");
    REACH_CHECK(esp_now_register_recv_cb(reach_now_recv), "now recv cb");
    esp_now_peer_info_t peer = {.channel = 0, .ifidx = WIFI_IF_STA, .encrypt = false};
    memcpy(peer.peer_addr, peer_addr, 6);
    REACH_CHECK(esp_now_add_peer(&peer), "now add peer");
    printf("CAND reach now exist=%d\n", esp_now_is_peer_exist(peer_addr));
    esp_now_peer_info_t got = {0};
    REACH_SOFT(esp_now_get_peer(peer_addr, &got), "now get peer");
    printf("CAND reach now get encrypt=%d ifidx=%d same=%d\n", got.encrypt, got.ifidx,
           memcmp(got.peer_addr, peer_addr, 6) == 0);
    memset(&got, 0, sizeof got);
    REACH_SOFT(esp_now_fetch_peer(true, &got), "now fetch head");
    printf("CAND reach now fetch same=%d\n", memcmp(got.peer_addr, peer_addr, 6) == 0);
    REACH_SOFT(esp_now_fetch_peer(false, &got), "now fetch next");
    esp_now_peer_num_t num = {0};
    REACH_SOFT(esp_now_get_peer_num(&num), "now peer num");
    printf("CAND reach now num total=%d encrypt=%d\n", num.total_num, num.encrypt_num);
    peer.encrypt = true;
    memcpy(peer.lmk, lmk, 16);
    REACH_SOFT(esp_now_mod_peer(&peer), "now mod peer");
    memset(&got, 0, sizeof got);
    REACH_SOFT(esp_now_get_peer(peer_addr, &got), "now get modified");
    printf("CAND reach now modified encrypt=%d\n", got.encrypt);
    esp_now_rate_config_t rate = {.phymode = WIFI_PHY_MODE_11G, .rate = WIFI_PHY_RATE_6M};
    REACH_SOFT(esp_now_set_peer_rate_config(peer_addr, &rate), "now peer rate");
    REACH_SOFT(esp_now_set_wake_window(50), "now wake window");
    uint8_t oui[3] = {0x02, 0x43, 0x33}, oui_back[3] = {0};
    REACH_SOFT(esp_now_set_user_oui(oui), "now set oui");
    REACH_SOFT(esp_now_get_user_oui(oui_back), "now get oui");
    printf("CAND reach now oui same=%d\n", memcmp(oui, oui_back, 3) == 0);
    esp_now_remain_on_channel_t roc = {.type = WIFI_ROC_REQ, .channel = C3_SCAN_CHANNEL,
                                       .sec_channel = WIFI_SECOND_CHAN_NONE, .wait_time_ms = 200};
    REACH_SOFT(esp_now_remain_on_channel(&roc), "now remain on channel");
    vTaskDelay(pdMS_TO_TICKS(400));
    static uint8_t buffer[sizeof(esp_now_switch_channel_t) + 16];
    esp_now_switch_channel_t *sw = (esp_now_switch_channel_t *)buffer;
    sw->type = WIFI_OFFCHAN_TX_REQ;
    sw->channel = C3_SCAN_CHANNEL;
    sw->sec_channel = WIFI_SECOND_CHAN_NONE;
    sw->wait_time_ms = 100;
    memcpy(sw->dest_mac, peer_addr, 6);
    sw->data_len = 9;
    memcpy(sw->data, "c3r sweep", 9);
    REACH_SOFT(esp_now_switch_channel_tx(sw), "now switch channel tx");
    vTaskDelay(pdMS_TO_TICKS(400));
    REACH_SOFT(esp_now_unregister_send_cb(), "now unregister send cb");
    REACH_SOFT(esp_now_unregister_recv_cb(), "now unregister recv cb");
    REACH_CHECK(esp_now_del_peer(peer_addr), "now del peer");
    printf("CAND reach now exist after delete=%d\n", esp_now_is_peer_exist(peer_addr));
    REACH_CHECK(esp_now_deinit(), "now deinit");
    return ESP_OK;
}
#endif

#ifdef C3_LIGHT_SLEEP
#include "esp_pm.h"
#include "esp_sleep.h"

/* Light sleep drops the USB-Serial-JTAG link: give the host time to reopen the port before logging. */
#define REACH_USB_BACK_MS 1500

static esp_err_t reach_light_sleep(const uint8_t ap[6], const uint8_t mac[6])
{
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "ls ps min-modem");
    vTaskDelay(pdMS_TO_TICKS(2000));
    esp_err_t results[4];
    esp_sleep_wakeup_cause_t causes[4];
    for (int i = 0; i < 4; i++) {
        printf("SLEEPWINDOW ms=%d\n", 500 + 300);  /* the host reopens the port when this has passed */
        fflush(stdout);
        vTaskDelay(pdMS_TO_TICKS(50));
        esp_sleep_enable_timer_wakeup(500 * 1000);
        results[i] = esp_light_sleep_start();
        causes[i] = esp_sleep_get_wakeup_cause();
        vTaskDelay(pdMS_TO_TICKS(REACH_USB_BACK_MS));
    }
    /* Logged together after the last window: a line printed soon after a wake can be lost while the
     * USB link recovers. The wake cause depends on the radio (a Wi-Fi event can end the sleep before
     * the timer), so it is information, not a comparison. */
    vTaskDelay(pdMS_TO_TICKS(REACH_USB_BACK_MS));
    for (int i = 0; i < 4; i++) {
        printf("CAND reach ls explicit %d err=0x%x\n", i, (unsigned)results[i]);
        printf("CANDINFO reach ls explicit %d cause=%d\n", i, (int)causes[i]);
    }
    wifi_ap_record_t info;
    printf("CAND reach ls explicit associated=%d\n", esp_wifi_sta_get_ap_info(&info) == ESP_OK);

    /* Automatic light sleep between beacons, with downlink arriving while the board sleeps. */
    esp_pm_config_t pm = {.max_freq_mhz = 160, .min_freq_mhz = 40, .light_sleep_enable = true};
    reach_host("traffic", mac, 3);
    printf("SLEEPWINDOW ms=%d\n", 8000 + 300);
    fflush(stdout);
    vTaskDelay(pdMS_TO_TICKS(50));
    esp_err_t on = esp_pm_configure(&pm);
    vTaskDelay(pdMS_TO_TICKS(8000));
    pm.light_sleep_enable = false;
    esp_err_t off = esp_pm_configure(&pm);
    vTaskDelay(pdMS_TO_TICKS(REACH_USB_BACK_MS));
    printf("CAND reach ls auto on err=0x%x off err=0x%x\n", (unsigned)on, (unsigned)off);
    printf("CAND reach ls auto associated=%d\n", esp_wifi_sta_get_ap_info(&info) == ESP_OK);
    unsigned up = reach_uplink(ap, mac, 200, 1500, 600);
    printf("CANDINFO reach ls uplink after auto=%u\n", up);
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "ls ps none");
    return ESP_OK;
}

#ifdef C3_PS_WORKLOADS
/* Coordinator-approved group A (libpp power save, 2026-12-19). The image is built with
 * CONFIG_ESP_PHY_MAC_BB_PD, CONFIG_ESP_WIFI_SLP_BEACON_LOST_OPT and CONFIG_ESP_WIFI_BSS_MAX_IDLE_SUPPORT.
 * Our own AP (hostapd wpa2-plain profile, DTIM 3) only: listen interval 3 under max modem sleep, an idle
 * stretch past the keep-alive time, a host-side beacon pause of at most 3 s, then automatic light sleep
 * at that listen interval. Lines that depend on radio timing are CANDINFO. */
static esp_err_t reach_ps_join(const wifi_config_t *config, const char *what)
{
    REACH_CHECK(esp_wifi_disconnect(), "ps disconnect");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_config(WIFI_IF_STA, (wifi_config_t *)config), "ps sta config");
    return reach_reconnect_retry(what);
}

static esp_err_t reach_ps_workloads(const wifi_config_t *station, const uint8_t ap[6], const uint8_t mac[6])
{
    wifi_config_t slow = *station;
    slow.sta.listen_interval = 3;
    ESP_RETURN_ON_ERROR(reach_ps_join(&slow, "ps reconnect listen 3"), "reach", "listen interval join");
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_MAX_MODEM), "ps max-modem");
    vTaskDelay(pdMS_TO_TICKS(15000));  /* idle past the 10 s keep-alive time */
    unsigned up = reach_uplink(ap, mac, 20, 1000, 200);
    wifi_ap_record_t info;
    printf("CANDINFO reach ps idle associated=%d uplink=%u\n", esp_wifi_sta_get_ap_info(&info) == ESP_OK, up);
    reach_disconnected = false;
    reach_host("beacon-pause", mac, 2);
    vTaskDelay(pdMS_TO_TICKS(15000));
    bool associated = esp_wifi_sta_get_ap_info(&info) == ESP_OK;
    printf("CANDINFO reach ps beacon pause associated=%d disconnected=%d\n", associated, reach_disconnected);
    if (!associated) {
        ESP_RETURN_ON_ERROR(reach_reconnect_retry("ps reconnect after pause"), "reach", "reconnect after pause");
    }
    esp_pm_config_t pm = {.max_freq_mhz = 160, .min_freq_mhz = 40, .light_sleep_enable = true};
    printf("SLEEPWINDOW ms=%d\n", 12000 + 300);
    fflush(stdout);
    vTaskDelay(pdMS_TO_TICKS(50));
    esp_err_t on = esp_pm_configure(&pm);
    vTaskDelay(pdMS_TO_TICKS(12000));
    pm.light_sleep_enable = false;
    esp_err_t off = esp_pm_configure(&pm);
    vTaskDelay(pdMS_TO_TICKS(REACH_USB_BACK_MS));
    printf("CAND reach ps auto on err=0x%x off err=0x%x\n", (unsigned)on, (unsigned)off);
    printf("CANDINFO reach ps auto associated=%d\n", esp_wifi_sta_get_ap_info(&info) == ESP_OK);
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "ps none");
    return reach_ps_join(station, "ps reconnect default listen");
}
#endif
#endif

#ifdef C3_TARGETED_WORKLOADS
#ifndef C3_ESPNOW_SWEEP
#include "esp_now.h"
#endif
/* Coordinator-approved image 1 (libpp reach, 2026-12-19): public APIs only. The promiscuous and CSI
 * callbacks only count; no frame contents, addresses or neighbour identities are printed. Radio:
 * channels 1 and 6 only (the SoftAP starts on 6 and follows the station to 1), ESP-NOW only to the
 * rig AP's own address on the home channel. Ends with the station reconnected in STA mode. */
static volatile unsigned tw_pkts[4], tw_ampdu, tw_csi;
static void tw_promisc_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *pkt = buf;
    if ((unsigned)type < 4) tw_pkts[type]++;
    if (pkt && pkt->rx_ctrl.aggregation) tw_ampdu++;
}
static void tw_csi_cb(void *ctx, wifi_csi_info_t *info)
{
    (void)ctx; (void)info;
    tw_csi++;
}
static void tw_now_sent(const esp_now_send_info_t *info, esp_now_send_status_t status) { (void)info; (void)status; }

static esp_err_t reach_targeted(const wifi_config_t *station, const uint8_t ap[6], const uint8_t mac[6])
{
    /* G1: promiscuous RX of every type while the link carries traffic (AMPDU frames counted). */
    memset((void *)tw_pkts, 0, sizeof tw_pkts); tw_ampdu = 0;
    wifi_promiscuous_filter_t all = {.filter_mask = WIFI_PROMIS_FILTER_MASK_ALL};
    REACH_CHECK(esp_wifi_set_promiscuous_rx_cb(tw_promisc_cb), "tw promisc cb");
    REACH_CHECK(esp_wifi_set_promiscuous_filter(&all), "tw promisc filter all");
    REACH_CHECK(esp_wifi_set_promiscuous(true), "tw promisc on");
    unsigned up = reach_uplink(ap, mac, 200, 1500, 600);
    vTaskDelay(pdMS_TO_TICKS(2000));
    REACH_CHECK(esp_wifi_set_promiscuous(false), "tw promisc off");
    printf("CANDINFO reach tw promisc mgmt=%u ctrl=%u data=%u misc=%u ampdu=%u uplink=%u\n",
           tw_pkts[0], tw_pkts[1], tw_pkts[2], tw_pkts[3], tw_ampdu, up);
    /* G2: control frames through the public control filter. */
    memset((void *)tw_pkts, 0, sizeof tw_pkts);
    wifi_promiscuous_filter_t ctrl = {.filter_mask = WIFI_PROMIS_FILTER_MASK_CTRL};
    wifi_promiscuous_filter_t ctrl_all = {.filter_mask = WIFI_PROMIS_CTRL_FILTER_MASK_ALL};
    REACH_CHECK(esp_wifi_set_promiscuous_filter(&ctrl), "tw promisc filter ctrl");
    REACH_CHECK(esp_wifi_set_promiscuous_ctrl_filter(&ctrl_all), "tw promisc ctrl filter");
    REACH_CHECK(esp_wifi_set_promiscuous(true), "tw promisc ctrl on");
    up = reach_uplink(ap, mac, 100, 1000, 600);
    vTaskDelay(pdMS_TO_TICKS(1500));
    REACH_CHECK(esp_wifi_set_promiscuous(false), "tw promisc ctrl off");
    printf("CANDINFO reach tw ctrl frames=%u uplink=%u\n", tw_pkts[1], up);
#ifdef CONFIG_ESP_WIFI_CSI_ENABLED
    /* G3: CSI (count only). */
    tw_csi = 0;
    wifi_csi_config_t csi = {.lltf_en = true, .htltf_en = true, .stbc_htltf2_en = true, .ltf_merge_en = true,
                             .channel_filter_en = true, .manu_scale = false, .shift = 0, .dump_ack_en = true};
    REACH_CHECK(esp_wifi_set_csi_rx_cb(tw_csi_cb, NULL), "tw csi cb");
    REACH_CHECK(esp_wifi_set_csi_config(&csi), "tw csi config");
    REACH_CHECK(esp_wifi_set_csi(true), "tw csi on");
    up = reach_uplink(ap, mac, 100, 1500, 600);
    vTaskDelay(pdMS_TO_TICKS(1000));
    REACH_CHECK(esp_wifi_set_csi(false), "tw csi off");
    printf("CANDINFO reach tw csi=%u uplink=%u\n", tw_csi, up);
#endif
    /* B: ESP-NOW connectionless wake window under modem sleep, to the rig AP's address only. */
    REACH_CHECK(esp_now_init(), "tw now init");
    REACH_CHECK(esp_now_register_send_cb(tw_now_sent), "tw now send cb");
    REACH_CHECK(esp_wifi_connectionless_module_set_wake_interval(100), "tw wake interval");
    REACH_CHECK(esp_now_set_wake_window(50), "tw wake window");
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "tw ps min");
    esp_now_peer_info_t peer = {.channel = 0, .ifidx = WIFI_IF_STA, .encrypt = false};
    memcpy(peer.peer_addr, ap, 6);
    REACH_CHECK(esp_now_add_peer(&peer), "tw now add peer");
    static const uint8_t body[8] = "c3-tw-1";
    for (int i = 0; i < 5; i++) {
        REACH_SOFT(esp_now_send(ap, body, sizeof body), "tw now send");
        vTaskDelay(pdMS_TO_TICKS(300));
    }
    vTaskDelay(pdMS_TO_TICKS(1500));
    REACH_CHECK(esp_now_del_peer(ap), "tw now del peer");
    REACH_CHECK(esp_now_deinit(), "tw now deinit");
    REACH_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "tw ps none");
    /* H: SoftAP on channel 6, then the station joins the rig AP on the home channel; the SoftAP
     * follows it there (channel switch announcement). Only channels 6 and C3_SCAN_CHANNEL. */
    REACH_CHECK(esp_wifi_disconnect(), "tw disconnect");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "tw apsta");
    wifi_config_t softap = {0};
    memcpy(softap.ap.ssid, C3_PROBE_SSID, sizeof C3_PROBE_SSID - 1);
    softap.ap.ssid_len = sizeof C3_PROBE_SSID - 1;
    softap.ap.channel = C3_SCAN_CHANNEL == 6 ? 1 : 6;
    softap.ap.max_connection = 1;
    if (sizeof C3_PROBE_PSK > 8) {
        memcpy(softap.ap.password, C3_PROBE_PSK, sizeof C3_PROBE_PSK);
        softap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    } else {
        softap.ap.authmode = WIFI_AUTH_OPEN;
    }
    REACH_CHECK(esp_wifi_set_config(WIFI_IF_AP, &softap), "tw softap config");
    REACH_CHECK(esp_wifi_set_max_tx_power(40), "tw txpower cap apsta");
    vTaskDelay(pdMS_TO_TICKS(800));
    ESP_RETURN_ON_ERROR(reach_reconnect("tw reconnect apsta"), "reach", "apsta reconnect");
    vTaskDelay(pdMS_TO_TICKS(1500));
    uint8_t primary; wifi_second_chan_t second;
    REACH_SOFT(esp_wifi_get_channel(&primary, &second), "tw channel");
    printf("CAND reach tw apsta channel=%u\n", primary);
    REACH_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "tw back to sta");
    vTaskDelay(pdMS_TO_TICKS(500));
    if (!reach_wait(&reach_connected, 1)) {
        ESP_RETURN_ON_ERROR(reach_reconnect("tw reconnect sta"), "reach", "sta reconnect");
    }
    /* The Wi-Fi deinit/reinit step was dropped from image 1 (2026-12-19): the diagnostic's own init (nvs_enable 0,
     * getter-pilot hooks) cannot be recreated here, and a failed reinit fails every later phase. */
    return ESP_OK;
}
#endif

#if defined(C3_TXOP_WORKLOADS) || defined(C3_DOWNLINK_WORKLOADS)
#include "esp_now.h"
/* Coordinator-approved group D (libpp TXOP/AMPDU/aging/retry limit, 2026-12-19). Uplink IPv4/UDP frames
 * to the rig AP's own address (TEST-NET-1 addresses, discard port): ieee80211_classify takes the TID
 * from the IPv4 TOS byte, so TOS 0xa0 and 0xe0 put them on AC_VI and AC_VO, whose EDCA TXOP limit is
 * nonzero. Retry exhaustion: a handful of unencrypted ESP-NOW frames to the rig AP's address only,
 * sent on channel 6 while the AP is on the home channel, so nothing acknowledges them. */
static unsigned reach_uplink_ip(const uint8_t ap[6], const uint8_t mac[6], uint8_t tos, unsigned count, unsigned ms,
                                uint16_t payload)
{
    static uint8_t frame[14 + 20 + 8 + 1200];
    if (payload > 1200) {
        payload = 1200;
    }
    uint16_t ip_len = (uint16_t)(20 + 8 + payload);
    memset(frame, 0, sizeof frame);
    memcpy(frame, ap, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x08;
    frame[13] = 0x00;
    uint8_t *ip = frame + 14;
    static const uint8_t src[4] = {192, 0, 2, 2}, dst[4] = {192, 0, 2, 1};
    ip[0] = 0x45; ip[1] = tos; ip[2] = ip_len >> 8; ip[3] = ip_len & 0xff;
    ip[6] = 0x40; ip[8] = 64; ip[9] = 17;
    memcpy(ip + 12, src, 4); memcpy(ip + 16, dst, 4);
    uint32_t sum = 0;
    for (int i = 0; i < 20; i += 2) {
        sum += (uint32_t)(ip[i] << 8 | ip[i + 1]);
    }
    while (sum >> 16) {
        sum = (sum & 0xffff) + (sum >> 16);
    }
    ip[10] = (uint8_t)(~sum >> 8); ip[11] = (uint8_t)~sum;
    uint8_t *udp = ip + 20;
    udp[0] = 0x27; udp[1] = 0x10;  /* source port 10000 */
    udp[3] = 9;                    /* discard */
    udp[4] = (uint8_t)((8 + payload) >> 8); udp[5] = (uint8_t)(8 + payload);
    memcpy(udp + 8, "c3-reach-txop", 13);
    unsigned sent = 0;
    TickType_t start = xTaskGetTickCount();
    for (unsigned i = 0; i < count; i++) {
        sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, (uint16_t)(14 + ip_len)) == 0;
        if (i % 4 == 3) {
            vTaskDelay(1);
        }
        if (xTaskGetTickCount() - start > pdMS_TO_TICKS(ms)) {
            break;
        }
    }
    return sent;
}

#endif

#ifdef C3_TXOP_WORKLOADS
static volatile unsigned txop_now_ok, txop_now_fail;
static void txop_now_sent(const esp_now_send_info_t *info, esp_now_send_status_t status)
{
    (void)info;
    if (status == ESP_NOW_SEND_SUCCESS) {
        txop_now_ok++;
    } else {
        txop_now_fail++;
    }
}

static esp_err_t reach_txop(const uint8_t ap[6], const uint8_t mac[6])
{
    /* 1: AC_VI and AC_VO bursts (TXOP). */
    static const struct { uint8_t tos; const char *name; } acs[] = {{0xa0, "vi"}, {0xe0, "vo"}};
    for (unsigned i = 0; i < 2; i++) {
        unsigned up = reach_uplink_ip(ap, mac, acs[i].tos, 600, 2000, 600);
        printf("CANDINFO reach txop %s uplink=%u\n", acs[i].name, up);
    }
    /* 2: a sustained burst on one TID, so the station opens a TX block-ack session (AMPDU). */
    unsigned up = reach_uplink_ip(ap, mac, 0x00, 1500, 3000, 1200);
    printf("CANDINFO reach txop ampdu uplink=%u\n", up);
    vTaskDelay(pdMS_TO_TICKS(500));
    /* 3: frame aging: 1 Mbps fixed while a backlog is queued faster than it can drain. */
    REACH_SOFT(esp_wifi_internal_set_fix_rate(WIFI_IF_STA, true, WIFI_PHY_RATE_1M_L), "txop fixrate 1M");
    up = reach_uplink_ip(ap, mac, 0x00, 400, 1500, 1200);
    vTaskDelay(pdMS_TO_TICKS(4000));
    REACH_SOFT(esp_wifi_internal_set_fix_rate(WIFI_IF_STA, false, WIFI_PHY_RATE_MCS0_LGI), "txop fixrate off");
    printf("CANDINFO reach txop aging uplink=%u\n", up);
    /* 4: retry exhaustion: ESP-NOW to the rig AP's address on channel 6 (the AP is on the home channel). */
    REACH_CHECK(esp_wifi_disconnect(), "txop disconnect");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_channel(6, WIFI_SECOND_CHAN_NONE), "txop channel 6");
    REACH_CHECK(esp_now_init(), "txop now init");
    REACH_CHECK(esp_now_register_send_cb(txop_now_sent), "txop now send cb");
    esp_now_peer_info_t peer = {.channel = 6, .ifidx = WIFI_IF_STA, .encrypt = false};
    memcpy(peer.peer_addr, ap, 6);
    REACH_CHECK(esp_now_add_peer(&peer), "txop now add peer");
    txop_now_ok = txop_now_fail = 0;
    static const uint8_t body[8] = "c3-txop";
    for (int i = 0; i < 5; i++) {
        REACH_SOFT(esp_now_send(ap, body, sizeof body), "txop now send");
        vTaskDelay(pdMS_TO_TICKS(300));
    }
    vTaskDelay(pdMS_TO_TICKS(1000));
    printf("CANDINFO reach txop retry-limit ok=%u fail=%u\n", txop_now_ok, txop_now_fail);
    REACH_CHECK(esp_now_del_peer(ap), "txop now del peer");
    REACH_CHECK(esp_now_deinit(), "txop now deinit");
    return reach_reconnect_retry("txop reconnect");
}
#endif

#ifdef C3_DOWNLINK_WORKLOADS
/* Coordinator-approved downlink image (libpp, 2026-12-19), the last phase of the default chain:
 * (i) a legacy (11b/g, non-HT) association, where lmacSetTxFrame's TXOP path applies, with AC_VI and
 * AC_VO uplink; (ii) a host downlink stream through our own AP (CANDHOST traffic: ordinary Ethernet
 * frames from the AP's interface to this station), counted by a count-only promiscuous callback, then
 * the AP's TX block-ack torn down (CANDHOST delba); (iii) esp_wifi_stop while an uplink burst is still
 * queued, then start and reconnect. The final heap-exhaustion deinit (iv) is in probe.c's rate_probe. */
static volatile unsigned dl_rx, dl_ampdu;
static void dl_promisc_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *pkt = buf;
    (void)type;
    dl_rx++;
    if (pkt && pkt->rx_ctrl.aggregation) dl_ampdu++;
}

static esp_err_t reach_downlink(const uint8_t ap[6], const uint8_t mac[6])
{
    /* (i) legacy association and TXOP. */
    REACH_CHECK(esp_wifi_disconnect(), "dl disconnect legacy");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G), "dl protocol bg");
    ESP_RETURN_ON_ERROR(reach_reconnect_retry("dl reconnect legacy"), "reach", "legacy join");
    wifi_phy_mode_t mode = WIFI_PHY_MODE_HT20;
    REACH_SOFT(esp_wifi_sta_get_negotiated_phymode(&mode), "dl phymode");
    printf("CAND reach dl legacy phymode=%d\n", (int)mode);
    static const struct { uint8_t tos; const char *name; } acs[] = {{0xa0, "vi"}, {0xe0, "vo"}};
    for (unsigned i = 0; i < 2; i++) {
        unsigned up = reach_uplink_ip(ap, mac, acs[i].tos, 600, 2000, 600);
        printf("CANDINFO reach dl legacy %s uplink=%u\n", acs[i].name, up);
    }
#ifdef C3_TXOP_SATURATE
    /* Coordinator-approved step (a), 2026-12-19: an unpaced AC_VI burst, frames back to back (a full TX
     * queue only yields one tick), so several MPDUs wait inside one TXOP: the TXOP queue states below
     * the request that hal_mac_fill_hwtxop and lmacProcessTxopQComplete act on. */
    unsigned sat = 0, full = 0;
    TickType_t sat_start = xTaskGetTickCount();
    while (sat < 2000 && xTaskGetTickCount() - sat_start < pdMS_TO_TICKS(3000)) {
        if (reach_uplink_ip(ap, mac, 0xa0, 1, 1000, 1200)) {
            sat++;
        } else {
            full++;
            vTaskDelay(1);
        }
    }
    vTaskDelay(pdMS_TO_TICKS(500));
    printf("CANDINFO reach dl legacy saturate sent=%u full=%u\n", sat, full);
#endif
    REACH_CHECK(esp_wifi_disconnect(), "dl disconnect ht");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N), "dl protocol bgn");
    ESP_RETURN_ON_ERROR(reach_reconnect_retry("dl reconnect ht"), "reach", "ht join");
    /* (ii) host downlink stream, counted only. */
    dl_rx = dl_ampdu = 0;
    wifi_promiscuous_filter_t data = {.filter_mask = WIFI_PROMIS_FILTER_MASK_DATA};
    REACH_CHECK(esp_wifi_set_promiscuous_rx_cb(dl_promisc_cb), "dl promisc cb");
    REACH_CHECK(esp_wifi_set_promiscuous_filter(&data), "dl promisc filter data");
    REACH_CHECK(esp_wifi_set_promiscuous(true), "dl promisc on");
    reach_host("traffic", mac, 8);
    vTaskDelay(pdMS_TO_TICKS(9500));
    REACH_CHECK(esp_wifi_set_promiscuous(false), "dl promisc off");
    printf("CANDINFO reach dl stream rx=%u ampdu=%u\n", dl_rx, dl_ampdu);
    reach_host("agg", mac, 1);
    vTaskDelay(pdMS_TO_TICKS(2000));
    reach_host("delba", mac, 1);
    vTaskDelay(pdMS_TO_TICKS(2000));
    reach_host("traffic", mac, 3);
    vTaskDelay(pdMS_TO_TICKS(4000));
    wifi_ap_record_t info;
    printf("CANDINFO reach dl after delba associated=%d\n", esp_wifi_sta_get_ap_info(&info) == ESP_OK);
    /* (iii) stop with the transmit queues busy. */
    unsigned up = reach_uplink_ip(ap, mac, 0x00, 1500, 3000, 1200);
    unsigned queued = 0;
    for (unsigned i = 0; i < 200; i++) {
        queued += reach_uplink_ip(ap, mac, 0x00, 1, 1000, 1200);
    }
    esp_err_t stop = esp_wifi_stop();
    printf("CANDINFO reach dl busy stop uplink=%u queued=%u\n", up, queued);
    REACH_CHECK(stop, "dl busy stop");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_start(), "dl start");
    REACH_CHECK(esp_wifi_set_max_tx_power(40), "dl txpower cap after start");
    return reach_reconnect_retry("dl reconnect after busy stop");
}
#endif

#ifdef C3_SECURITY_WORKLOADS
#include "esp_now.h"
/* Coordinator-approved group C (libpp TKIP/PMF, 2026-12-19), last in the default chain, run against
 * our own TKIP-only AP: (i) ordinary unfragmented TKIP traffic both ways, with a count-only
 * promiscuous callback that counts fragmented data frames (none expected: no fragmentation threshold
 * is set on either side); (ii) esp_wifi_disconnect with an uplink burst still queued; (iv) after
 * disassociating, a few unencrypted ESP-NOW frames at 1 Mbps to the rig AP's address only, on channel
 * 6 (unacknowledged, so still retrying), then an immediate esp_wifi_stop. (iii), PMF on the SoftAP, is
 * C3_SOFTAP_PMF in probe.c. */
static volatile unsigned sec_rx, sec_frag;
static void sec_promisc_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *pkt = buf;
    (void)type;
    sec_rx++;
    if (pkt && pkt->rx_ctrl.sig_len >= 24) {
        const uint8_t *h = pkt->payload;
        if ((h[1] & 0x04) || (h[22] & 0x0f)) sec_frag++;  /* More Fragments, or a fragment number */
    }
}
static void sec_now_sent(const esp_now_send_info_t *info, esp_now_send_status_t status) { (void)info; (void)status; }

static esp_err_t reach_security(const uint8_t ap[6], const uint8_t mac[6])
{
    /* (i) TKIP traffic both ways, fragments counted only. */
    sec_rx = sec_frag = 0;
    wifi_promiscuous_filter_t data = {.filter_mask = WIFI_PROMIS_FILTER_MASK_DATA};
    REACH_CHECK(esp_wifi_set_promiscuous_rx_cb(sec_promisc_cb), "sec promisc cb");
    REACH_CHECK(esp_wifi_set_promiscuous_filter(&data), "sec promisc filter data");
    REACH_CHECK(esp_wifi_set_promiscuous(true), "sec promisc on");
    reach_host("traffic", mac, 3);
    vTaskDelay(pdMS_TO_TICKS(3500));
    unsigned up = reach_uplink(ap, mac, 300, 2000, 1000);
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_promiscuous(false), "sec promisc off");
    printf("CANDINFO reach sec tkip rx=%u fragmented=%u uplink=%u\n", sec_rx, sec_frag, up);
    /* (ii) disconnect with uplink queued. */
    up = reach_uplink(ap, mac, 200, 300, 1200);
    esp_err_t disc = esp_wifi_disconnect();
    printf("CANDINFO reach sec busy disconnect uplink=%u\n", up);
    REACH_CHECK(disc, "sec busy disconnect");
    vTaskDelay(pdMS_TO_TICKS(800));
    ESP_RETURN_ON_ERROR(reach_reconnect_retry("sec reconnect"), "reach", "sec reconnect");
    /* (iv) stop while unacknowledged ESP-NOW frames are still retrying. */
    REACH_CHECK(esp_wifi_disconnect(), "sec disconnect for stop");
    vTaskDelay(pdMS_TO_TICKS(500));
    REACH_CHECK(esp_wifi_set_channel(6, WIFI_SECOND_CHAN_NONE), "sec channel 6");
    REACH_CHECK(esp_now_init(), "sec now init");
    REACH_CHECK(esp_now_register_send_cb(sec_now_sent), "sec now send cb");
    esp_now_peer_info_t peer = {.channel = 6, .ifidx = WIFI_IF_STA, .encrypt = false};
    memcpy(peer.peer_addr, ap, 6);
    REACH_CHECK(esp_now_add_peer(&peer), "sec now add peer");
    esp_now_rate_config_t rate = {.phymode = WIFI_PHY_MODE_11B, .rate = WIFI_PHY_RATE_1M_L};
    REACH_SOFT(esp_now_set_peer_rate_config(ap, &rate), "sec now rate 1M");
    static const uint8_t body[200] = "c3-sec-stop";
    unsigned sent = 0;
    for (int i = 0; i < 5; i++) {
        sent += esp_now_send(ap, body, sizeof body) == ESP_OK;
    }
    esp_err_t stop = esp_wifi_stop();
    printf("CANDINFO reach sec retry-pending stop sent=%u\n", sent);
    REACH_CHECK(stop, "sec retry-pending stop");
    REACH_CHECK(esp_now_deinit(), "sec now deinit");
    REACH_CHECK(esp_wifi_start(), "sec start");
    REACH_CHECK(esp_wifi_set_max_tx_power(40), "sec txpower cap after start");
    return reach_reconnect_retry("sec reconnect after stop");
}
#endif

esp_err_t reach_sta_workloads(const wifi_config_t *station)
{
    const uint8_t *ap = station->sta.bssid;
    uint8_t mac[6];
    REACH_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "sta mac");
    REACH_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, reach_on_event, NULL), "connected handler");
    REACH_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, reach_on_event, NULL), "disconnected handler");
#if defined(C3_LIGHT_SLEEP)
    esp_err_t err = reach_light_sleep(ap, mac);
#ifdef C3_PS_WORKLOADS
    if (err == ESP_OK) {
        err = reach_ps_workloads(station, ap, mac);
    }
#endif
#elif defined(C3_ESPNOW_SWEEP)
    esp_err_t err = reach_espnow_sweep();
    (void)ap;
#elif defined(C3_PS_BCAST_PROBE)
    esp_err_t err = reach_ps_bcast(mac);
#else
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
#ifdef C3_TARGETED_WORKLOADS
    if (err == ESP_OK) {
        err = reach_targeted(station, ap, mac);
    }
#endif
#ifdef C3_TXOP_WORKLOADS
    if (err == ESP_OK) {
        err = reach_txop(ap, mac);
    }
#endif
#ifdef C3_DOWNLINK_WORKLOADS
    if (err == ESP_OK) {
        err = reach_downlink(ap, mac);
    }
#endif
#ifdef C3_SECURITY_WORKLOADS
    if (err == ESP_OK) {
        err = reach_security(ap, mac);
    }
#endif
#endif
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, reach_on_event);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, reach_on_event);
    ESP_RETURN_ON_ERROR(err, "reach", "reach STA workloads");
    puts("CAND reach sta workloads passed");
    return ESP_OK;
}
