/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Smartconfig workload (C3 snowball 06): the board starts unprovisioned and runs the phases of
 * CONFIG_APP_SC_PLAN, one smartconfig session each. The host (bench/app-ab/sc_round.py) reads
 * "APP sc phase" lines and runs the matching sender on the rig AP's channel.
 *
 *   t  ESP-Touch            a  AirKiss              b  ESP-Touch + AirKiss (host sends v1)
 *   v  ESP-Touch v2         f  ESP-Touch, fast mode
 *   c  ESP-Touch v2 with crypt (CONFIG_APP_SC_V2_KEY, a throwaway key from the rig layer)
 *   n  ESP-Touch v2; the host leaves the SSID out and sends reserved data (the device rejects an
 *      empty SSID: no credentials expected)
 *   p  ESP-Touch v2 after esp_wifi_set_band_mode(WIFI_BAND_MODE_AUTO) (result printed; set back to
 *      2.4 GHz only when the phase ends); the host sends a header BSSID CRC that matches no AP.
 *      sc_recv_completed looks the AP up by that CRC (sc_cmp_bssid_crc) only when the band mode in
 *      g_wifi_nvs is AUTO, so this shows whether the C3 accepts it.
 *   w  ESP-Touch v2; the host stops sending 4 s after it starts, so the locked v2 receiver times out
 *      and scans again (no credentials expected)
 *   x  ESP-Touch v2; the host's first 10 passes alternate damaged (drops that skip an 802.11
 *      sequence number, swaps, altered values; seeded) and clean
 *   l  ESP-Touch v2 with smartconfig's own log on (enable_log: its debug dumps); the host redacts
 *      the serial log before writing it
 *   d  ESP-Touch v2 from a second BSSID B of ours: the board announces the phase ("APP sc pre
 *      phase") and waits 3 s so the host's beacons for B (channel 6, DS Parameter Set = 5) are on
 *      air before the scan; B's v2 frames on channel 6 then disagree with B's channel in the scan
 *      list ("fix channel")
 *   r  ESP-Touch timeout/restart: the host sends guide codes only, then stops; the phase waits
 *      out CONFIG_APP_SC_PHASE_S and expects no credentials
 *
 * A phase that receives credentials compares them with the rig's (CONFIG_APP_WIFI_SSID/PASSWORD;
 * neither is printed), joins the AP, waits for the IP and the smartconfig ACK, then stops.
 *
 * Radio guard (coordinator ruling, snowball 06), identical in every image of this app:
 *   - country "01", channels 1-6, manual policy;
 *   - esp_wifi_set_channel is wrapped: a primary channel above 6 is refused (ESP_ERR_INVALID_ARG)
 *     and counted;
 *   - esp_wifi_promiscuous_scan_start is wrapped: the scan becomes passive (120 ms) on channel
 *     bitmap 0x7E (1-6).
 * "APP sc guard" reports the counters at the end of each phase. Smartconfig's own log
 * (enable_log) stays off unless CONFIG_APP_SC_LOG or an 'l' phase: it can print other devices'
 * addresses, so sc_round.py redacts the serial log before it writes it. */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "esp_attr.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_smartconfig.h"
#include "esp_wifi.h"
#include "nvs_flash.h"

#define BIT_CREDS BIT0
#define BIT_IP BIT1
#define BIT_ACK BIT2
#define MAX_CHANNEL 6
#ifdef CONFIG_APP_SC_LOG
#define SC_LOG true
#else
#define SC_LOG false
#endif

static EventGroupHandle_t s_ev;
static volatile uint32_t s_refused, s_set_ok, s_scans, s_max_req;
static volatile int s_creds_ok, s_creds_type;
static volatile bool s_connect;
static volatile char s_kind;


esp_err_t __real_esp_wifi_set_channel(uint8_t primary, wifi_second_chan_t second);
esp_err_t __wrap_esp_wifi_set_channel(uint8_t primary, wifi_second_chan_t second)
{
    if (primary > s_max_req)
        s_max_req = primary;
    if (primary == 0 || primary > MAX_CHANNEL) {
        s_refused++;
        return ESP_ERR_INVALID_ARG;
    }
    s_set_ok++;
    return __real_esp_wifi_set_channel(primary, second);
}

esp_err_t __real_esp_wifi_promiscuous_scan_start(const wifi_scan_config_t *config, void *cb);
esp_err_t __wrap_esp_wifi_promiscuous_scan_start(const wifi_scan_config_t *config, void *cb)
{
    wifi_scan_config_t guarded = *config;
    guarded.channel = 0;
    guarded.channel_bitmap.ghz_2_channels = 0x7E;
    guarded.scan_type = WIFI_SCAN_TYPE_PASSIVE;
    guarded.scan_time.passive = 120;
    s_scans++;
    return __real_esp_wifi_promiscuous_scan_start(&guarded, cb);
}

#ifdef CONFIG_APP_SC_RXDIAG
/* Development only: frames whose transmitter or source is our own phone address (nothing else is
 * looked at), passed on to smartconfig's callback unchanged. */
static wifi_promiscuous_cb_t s_sc_cb;
static uint8_t s_phone[6];
static volatile uint32_t s_own, s_own_retry, s_own_todds, s_own_fromds, s_all;
static volatile uint16_t s_lens[24];
esp_err_t __real_esp_wifi_set_promiscuous_rx_cb(wifi_promiscuous_cb_t cb);
static void IRAM_ATTR diag_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    const wifi_promiscuous_pkt_t *p = buf;
    s_all++;
    if (type == WIFI_PKT_DATA && p->rx_ctrl.sig_len >= 24) {
        const uint8_t *h = p->payload;
        if (memcmp(h + 10, s_phone, 6) == 0 || memcmp(h + 16, s_phone, 6) == 0) {
            if (s_own < 24)
                s_lens[s_own] = p->rx_ctrl.sig_len;
            s_own++;
            if (h[1] & 0x08)
                s_own_retry++;
            if ((h[1] & 3) == 1)
                s_own_todds++;
            if ((h[1] & 3) == 2)
                s_own_fromds++;
        }
    }
    if (s_sc_cb)
        s_sc_cb(buf, type);
}
esp_err_t __wrap_esp_wifi_set_promiscuous_rx_cb(wifi_promiscuous_cb_t cb)
{
    s_sc_cb = cb;
    return __real_esp_wifi_set_promiscuous_rx_cb(cb ? diag_cb : NULL);
}
static void diag_report(int index)
{
    printf("APP sc rxdiag phase %d all=%lu own=%lu retry=%lu todds=%lu fromds=%lu lens=", index, (unsigned long)s_all,
           (unsigned long)s_own, (unsigned long)s_own_retry, (unsigned long)s_own_todds, (unsigned long)s_own_fromds);
    for (int i = 0; i < 24 && i < (int)s_own; i++)
        printf("%u%s", s_lens[i], i + 1 < 24 && i + 1 < (int)s_own ? "," : "");
    printf("\n");
    s_all = s_own = s_own_retry = s_own_todds = s_own_fromds = 0;
}
#else
static void diag_report(int index) { (void)index; }
#endif

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == SC_EVENT && id == SC_EVENT_SCAN_DONE) {
        printf("APP sc event scan_done\n");
    } else if (base == SC_EVENT && id == SC_EVENT_FOUND_CHANNEL) {
        printf("APP sc event found_channel\n");

    } else if (base == SC_EVENT && id == SC_EVENT_GOT_SSID_PSWD) {
        const smartconfig_event_got_ssid_pswd_t *evt = data;
        char ssid[33] = {0}, pass[65] = {0};
        memcpy(ssid, evt->ssid, sizeof evt->ssid);
        memcpy(pass, evt->password, sizeof evt->password);
        int ssid_ok = strcmp(ssid, CONFIG_APP_WIFI_SSID) == 0;
        int pass_ok = strcmp(pass, CONFIG_APP_WIFI_PASSWORD) == 0;
        s_creds_ok = ssid_ok && pass_ok;
        s_creds_type = evt->type;
        printf("APP sc event got_ssid_pswd type=%d ssid_ok=%d pass_ok=%d bssid_set=%d\n", evt->type, ssid_ok,
               pass_ok, evt->bssid_set);
        if (evt->type == SC_TYPE_ESPTOUCH_V2) {
            uint8_t rvd[33] = {0};
            esp_err_t err = esp_smartconfig_get_rvd_data(rvd, sizeof rvd - 1);
            printf("APP sc rvd_data err=%d len=%u\n", err, (unsigned)strlen((char *)rvd));
        }
        if (s_creds_ok) {
            wifi_config_t cfg = {0};
            memcpy(cfg.sta.ssid, evt->ssid, sizeof cfg.sta.ssid);
            memcpy(cfg.sta.password, evt->password, sizeof cfg.sta.password);
            cfg.sta.bssid_set = evt->bssid_set;
            memcpy(cfg.sta.bssid, evt->bssid, sizeof cfg.sta.bssid);
            esp_wifi_disconnect();
            esp_wifi_set_config(WIFI_IF_STA, &cfg);
            s_connect = true;
            esp_wifi_connect();
        }
        xEventGroupSetBits(s_ev, BIT_CREDS);
    } else if (base == SC_EVENT && id == SC_EVENT_SEND_ACK_DONE) {
        printf("APP sc event ack_done\n");
        xEventGroupSetBits(s_ev, BIT_ACK);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        if (s_connect)
            esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        printf("APP sc got_ip\n");
        xEventGroupSetBits(s_ev, BIT_IP);
    }
}

static smartconfig_type_t phase_type(char p)
{
    switch (p) {
    case 'a': return SC_TYPE_AIRKISS;
    case 'b': return SC_TYPE_ESPTOUCH_AIRKISS;
    case 'v':
    case 'c':
    case 'n':
    case 'p':
    case 'w':
    case 'x':
    case 'l':
    case 'd': return SC_TYPE_ESPTOUCH_V2;
    default: return SC_TYPE_ESPTOUCH;
    }
}

static void run_phase(int index, char p)
{
    smartconfig_type_t type = phase_type(p);
    xEventGroupClearBits(s_ev, BIT_CREDS | BIT_IP | BIT_ACK);
    s_creds_ok = 0;
    s_connect = false;
    s_refused = s_set_ok = s_scans = s_max_req = 0;
    s_kind = p;

    if (p == 'p') {
        esp_err_t e_band = esp_wifi_set_band_mode(WIFI_BAND_MODE_AUTO);
        wifi_band_mode_t band = 0;
        esp_wifi_get_band_mode(&band);
        printf("APP sc band auto err=%d now=%d\n", e_band, (int)band);
    }
    if (p == 'd') {
        printf("APP sc pre phase %d kind=%c\n", index, p);
        vTaskDelay(pdMS_TO_TICKS(3000));
    }
    esp_err_t e_type = esp_smartconfig_set_type(type);
    esp_err_t e_to = esp_esptouch_set_timeout(CONFIG_APP_SC_TIMEOUT_S);
    esp_err_t e_fast = esp_smartconfig_fast_mode(p == 'f');
    smartconfig_start_config_t cfg = SMARTCONFIG_START_CONFIG_DEFAULT();
    cfg.enable_log = SC_LOG || p == 'l';
    static char key[] = CONFIG_APP_SC_V2_KEY;
    _Static_assert(sizeof key == 17, "CONFIG_APP_SC_V2_KEY must be 16 characters");
    cfg.esp_touch_v2_enable_crypt = p == 'c';
    cfg.esp_touch_v2_key = p == 'c' ? key : NULL;
    esp_err_t e_start = esp_smartconfig_start(&cfg);
    /* The host starts its sender on this line. */
    printf("APP sc phase %d kind=%c type=%d set_type=%d set_timeout=%d fast=%d start=%d\n", index, p, (int)type,
           e_type, e_to, e_fast, e_start);

    EventBits_t bits = xEventGroupWaitBits(s_ev, BIT_CREDS, pdFALSE, pdTRUE,
                                           pdMS_TO_TICKS(CONFIG_APP_SC_PHASE_S * 1000));
    int got_ip = 0, ack = 0;
    if ((bits & BIT_CREDS) && s_creds_ok) {
        got_ip = (xEventGroupWaitBits(s_ev, BIT_IP, pdFALSE, pdTRUE, pdMS_TO_TICKS(30000)) & BIT_IP) != 0;
        if (got_ip)
            ack = (xEventGroupWaitBits(s_ev, BIT_ACK, pdFALSE, pdTRUE, pdMS_TO_TICKS(30000)) & BIT_ACK) != 0;
    }
    esp_err_t e_stop = esp_smartconfig_stop();
    s_connect = false;
    esp_wifi_disconnect();
    if (p == 'p') {
        esp_err_t e_band = esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY);
        printf("APP sc band 2g err=%d\n", e_band);
    }
    s_kind = 0;
    diag_report(index);
    printf("APP sc guard phase %d refused=%lu set_ok=%lu scans=%lu max_req=%lu\n", index, (unsigned long)s_refused,
           (unsigned long)s_set_ok, (unsigned long)s_scans, (unsigned long)s_max_req);
    printf("APP sc phase %d done kind=%c creds=%d creds_ok=%d got_ip=%d ack=%d stop=%d\n", index, p,
           (bits & BIT_CREDS) != 0, s_creds_ok, got_ip, ack, e_stop);
    vTaskDelay(pdMS_TO_TICKS(2000));
}

void app_main(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    s_ev = xEventGroupCreate();
#ifdef CONFIG_APP_SC_RXDIAG
    sscanf(CONFIG_APP_SC_PHONE, "%hhx:%hhx:%hhx:%hhx:%hhx:%hhx", &s_phone[0], &s_phone[1], &s_phone[2], &s_phone[3],
           &s_phone[4], &s_phone[5]);
#endif
    esp_netif_init();
    esp_event_loop_create_default();
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    esp_event_handler_register(SC_EVENT, ESP_EVENT_ANY_ID, on_event, NULL);
    esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_event, NULL);
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL);
    wifi_country_t country = {.cc = "01", .schan = 1, .nchan = MAX_CHANNEL, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    esp_err_t e_country = esp_wifi_set_country(&country);
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_err_t e_power = esp_wifi_set_max_tx_power(40);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("APP sc boot version=%s country=%d txpower_q=%d set_power=%d plan=%s\n", esp_smartconfig_get_version(),
           e_country, power, e_power, CONFIG_APP_SC_PLAN);
    const char *plan = CONFIG_APP_SC_PLAN;
    for (int i = 0; plan[i]; i++)
        run_phase(i, plan[i]);
    printf("APP sc plan done\n");
}
