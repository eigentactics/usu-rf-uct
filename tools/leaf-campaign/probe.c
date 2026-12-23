/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef C3_DOWNLINK_WORKLOADS
#include "esp_heap_caps.h"
#endif
#include "esp_attr.h"
#include "esp_check.h"
#include "esp_event.h"
#include "esp_random.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// Only the submitted translation units are compiled with -finstrument-functions.
// Read linker addresses as data without assuming a common function signature.
#define TRACE_SYMBOL(name) extern const char address_##name[] __asm__(#name);
#include "rate-symbols.inc"
#undef TRACE_SYMBOL

static struct {
    const char *name;
    const void *function;
    uintptr_t return_address;
} trace[] = {
#define TRACE_SYMBOL(name) {#name, address_##name, 0},
#include "rate-symbols.inc"
#undef TRACE_SYMBOL
    {NULL, NULL, 0},
};

// Bodies whose distinct callers are all wanted, not only the last one (rate-watch.inc,
// from C3_TRACE_ALL_CALLERS): up to WATCH_CALLERS distinct return addresses each, in
// first-seen order, and a count of further distinct ones that did not fit.
#define WATCH_CALLERS 6u
#define WATCH_SYMBOL(name) extern const char watch_address_##name[] __asm__(#name);
#include "rate-watch.inc"
#undef WATCH_SYMBOL
static DRAM_ATTR struct {
    const char *name;
    const void *function;
    uintptr_t callers[WATCH_CALLERS];
    uint32_t more;
} watch[] = {
#define WATCH_SYMBOL(name) {#name, watch_address_##name, {0}, 0},
#include "rate-watch.inc"
#undef WATCH_SYMBOL
    {NULL, NULL, {0}, 0},
};

// Called only when a traced body's caller differs from the last one recorded.
static IRAM_ATTR void watch_caller(const void *function, uintptr_t caller)
{
    for (size_t w = 0; watch[w].name; w++) {
        if (watch[w].function != function) {
            continue;
        }
        unsigned long mstatus;
        __asm__ volatile("csrrci %0, mstatus, 8" : "=r"(mstatus));
        size_t k = 0;
        while (k < WATCH_CALLERS && watch[w].callers[k] != 0 && watch[w].callers[k] != caller) {
            k++;
        }
        if (k == WATCH_CALLERS) {
            watch[w].more++;
        } else if (watch[w].callers[k] == 0) {
            watch[w].callers[k] = caller;
        }
        __asm__ volatile("csrw mstatus, %0" ::"r"(mstatus));
        return;
    }
}

#ifdef C3_COVERAGE
// Every instrumented reconstruction records its first caller here. Instrumented
// code also runs from ISRs and with the flash cache disabled, so the hook and
// table live in IRAM/DRAM and claim slots with interrupts masked. The hook must
// stay cheap on the RX path: each slot caches the function's trace[] index so
// the linear trace scan runs once per function, not once per call.
#define COVER_SLOTS 2048u
static DRAM_ATTR struct {
    uintptr_t function;
    uintptr_t caller;
    int32_t trace_index;
} cover[COVER_SLOTS];
static DRAM_ATTR uint32_t cover_overflow;

static IRAM_ATTR int32_t trace_index_of(uintptr_t function)
{
    for (size_t i = 0; trace[i].name; i++) {
        if ((uintptr_t)trace[i].function == function) {
            return (int32_t)i;
        }
    }
    return -1;
}

IRAM_ATTR void __cyg_profile_func_enter(void *function_ptr, void *caller_ptr)
{
    uintptr_t function = (uintptr_t)function_ptr, caller = (uintptr_t)caller_ptr;
    uint32_t slot = (uint32_t)(function >> 1) * 2654435761u;
    for (uint32_t probe = 0; probe < COVER_SLOTS; probe++, slot++) {
        slot &= COVER_SLOTS - 1;
        uintptr_t seen = __atomic_load_n(&cover[slot].function, __ATOMIC_ACQUIRE);
        if (seen == 0) {
            int32_t index = trace_index_of(function);
            unsigned long mstatus;
            __asm__ volatile("csrrci %0, mstatus, 8" : "=r"(mstatus));
            if (cover[slot].function == 0) {
                cover[slot].caller = caller;
                cover[slot].trace_index = index;
                __atomic_store_n(&cover[slot].function, function, __ATOMIC_RELEASE);
            }
            __asm__ volatile("csrw mstatus, %0" ::"r"(mstatus));
            seen = cover[slot].function;
        }
        if (seen == function) {
            int32_t index = cover[slot].trace_index;
            if (index >= 0) {
                if (__atomic_exchange_n(&trace[index].return_address, caller, __ATOMIC_RELAXED) != caller) {
                    watch_caller(trace[index].function, caller);
                }
            }
            return;
        }
    }
    cover_overflow++;
}
#else
IRAM_ATTR void __cyg_profile_func_enter(void *function, void *caller)
{
    for (size_t i = 0; trace[i].name; i++) {
        if (trace[i].function == function) {
            if (__atomic_exchange_n(&trace[i].return_address, (uintptr_t)caller, __ATOMIC_RELAXED) !=
                (uintptr_t)caller) {
                watch_caller(function, (uintptr_t)caller);
            }
            break;
        }
    }
}
#endif

IRAM_ATTR void __cyg_profile_func_exit(void *function, void *caller)
{
    (void)function;
    (void)caller;
}

static volatile bool sta_connected;

static void on_sta_connected(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)id; (void)data;
    sta_connected = true;
}

#ifdef C3_CANDIDATE2_WORKLOADS
static volatile int sta_disconnect_reason;
static void on_sta_disconnected(void *arg, esp_event_base_t base, int32_t id, void *data);
static bool wait_flag(volatile bool *flag, unsigned tenths);
#endif

#ifdef C3_CANDIDATE_WORKLOADS
// Candidate-reach steps (evidence/candidates-01): ordinary public IDF APIs that a
// normal app calls, so the coverage build can show real callers reaching the C bodies.
// Every "CAND" line is deterministic and compared retail against source
// (tools/verify-candidate-workloads.py); "CANDINFO" lines carry RF-dependent counts.
// Radio rules: receive-only sniffing; every transmission (vendor-IE probe requests, one
// action frame, one ESP-NOW frame, one raw probe request) stays on C3_SCAN_CHANNEL,
// addressed to the rig's own AP or carrying the rig's own SSID, at the rig's TX cap.
#include "esp_now.h"
#include "esp_private/wifi.h"

static volatile unsigned cand_rx_frames;
static esp_err_t cand_sta_rxcb(void *buffer, uint16_t len, void *eb)
{
    (void)buffer; (void)len;
    cand_rx_frames++;
    esp_wifi_internal_free_rx_buffer(eb);
    return ESP_OK;
}

#define CAND_CHECK(call, what) do { esp_err_t cand_err = (call); \
        printf("CAND %s err=0x%x\n", what, (unsigned)cand_err); \
        ESP_RETURN_ON_ERROR(cand_err, "cand", "%s", what); } while (0)

static volatile unsigned cand_promisc_frames;
static void cand_promisc_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    (void)buf; (void)type;
    cand_promisc_frames++;
}

static volatile unsigned cand_vendor_ies;
static void cand_vendor_ie_cb(void *ctx, wifi_vendor_ie_type_t type, const uint8_t sa[6],
                              const vendor_ie_data_t *vnd_ie, int rssi)
{
    (void)ctx; (void)type; (void)sa; (void)vnd_ie; (void)rssi;
    cand_vendor_ies++;
}

static volatile bool cand_now_sent;
static void cand_now_send_cb(const esp_now_send_info_t *tx_info, esp_now_send_status_t status)
{
    (void)tx_info; (void)status;
    cand_now_sent = true;
}

static volatile bool cand_raw_done;
static void cand_raw_tx_cb(const esp_80211_tx_info_t *tx_info)
{
    (void)tx_info;
    cand_raw_done = true;
}

static volatile bool cand_roc_done;
static void cand_roc_done_cb(uint32_t context, uint8_t op_id, wifi_roc_done_status_t status)
{
    (void)context; (void)op_id; (void)status;
    cand_roc_done = true;
}

static int cand_action_rx_cb(uint8_t *hdr, uint8_t *payload, size_t len, uint8_t channel)
{
    (void)hdr; (void)payload; (void)len; (void)channel;
    return 0;
}

static esp_err_t cand_scan(const char *what, const wifi_scan_config_t *scan, const uint8_t bssid[6])
{
    CAND_CHECK(esp_wifi_scan_start(scan, true), what);
    uint16_t number = 0;
    ESP_RETURN_ON_ERROR(esp_wifi_scan_get_ap_num(&number), "cand", "ap num");
    int found = 0;
    wifi_ap_record_t record;
    // Drain one record at a time (esp_wifi_scan_get_ap_record) rather than in bulk.
    while (esp_wifi_scan_get_ap_record(&record) == ESP_OK) {
        found |= memcmp(record.bssid, bssid, 6) == 0;
    }
    ESP_RETURN_ON_ERROR(esp_wifi_clear_ap_list(), "cand", "clear ap list");
    printf("CAND %s found=%d\n", what, found);
    printf("CANDINFO %s records=%u\n", what, number);
    ESP_RETURN_ON_FALSE(found, ESP_FAIL, "cand", "%s: controlled AP missing", what);
    return ESP_OK;
}

// While associated to the rig AP in station mode.
static esp_err_t cand_sta_workloads(const wifi_config_t *station)
{
    const uint8_t *bssid = station->sta.bssid;
    // Scan parameters: read and write back the defaults (scan_set_* setters).
    wifi_scan_default_params_t params;
    CAND_CHECK(esp_wifi_get_scan_parameters(&params), "get scan parameters");
    printf("CAND scan parameters active=%u-%u passive=%u home=%u offchan=%u\n",
           (unsigned)params.scan_time.active.min, (unsigned)params.scan_time.active.max,
           (unsigned)params.scan_time.passive, params.home_chan_dwell_time, params.max_offchan_duration_ms);
    CAND_CHECK(esp_wifi_set_scan_parameters(&params), "set scan parameters");

    // Vendor IE in probe requests plus the vendor IE receive callback.
    static const uint8_t vendor_ie[] = {WIFI_VENDOR_IE_ELEMENT_ID, 7, 0x02, 0x43, 0x33, 0x01, 'c', 'a', 'n'};
    CAND_CHECK(esp_wifi_set_vendor_ie_cb(cand_vendor_ie_cb, NULL), "vendor ie cb");
    CAND_CHECK(esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_PROBE_REQ, WIFI_VND_IE_ID_0, vendor_ie),
               "vendor ie probe req on");
    wifi_scan_config_t scan = {.channel = C3_SCAN_CHANNEL, .scan_type = WIFI_SCAN_TYPE_ACTIVE,
                               .ssid = (uint8_t *)station->sta.ssid, .show_hidden = true};
    ESP_RETURN_ON_ERROR(cand_scan("ssid scan", &scan, bssid), "cand", "ssid scan");
    CAND_CHECK(esp_wifi_set_vendor_ie(false, WIFI_VND_IE_TYPE_PROBE_REQ, WIFI_VND_IE_ID_0, vendor_ie),
               "vendor ie probe req off");
    CAND_CHECK(esp_wifi_set_vendor_ie_cb(NULL, NULL), "vendor ie cb off");
    printf("CANDINFO vendor ies=%u\n", cand_vendor_ies);

    // Passive scans receive only: the home channel, then every channel.
    scan = (wifi_scan_config_t){.channel = C3_SCAN_CHANNEL, .scan_type = WIFI_SCAN_TYPE_PASSIVE,
                                .scan_time.passive = 150};
    ESP_RETURN_ON_ERROR(cand_scan("passive home scan", &scan, bssid), "cand", "passive scan");
    scan = (wifi_scan_config_t){.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                                .home_chan_dwell_time = 60};
    ESP_RETURN_ON_ERROR(cand_scan("passive all-channel scan", &scan, bssid), "cand", "all-channel scan");
    // An asynchronous scan stopped early.
    scan = (wifi_scan_config_t){.channel = C3_SCAN_CHANNEL, .scan_type = WIFI_SCAN_TYPE_PASSIVE,
                                .scan_time.passive = 1500};
    CAND_CHECK(esp_wifi_scan_start(&scan, false), "async scan");
    vTaskDelay(pdMS_TO_TICKS(200));
    CAND_CHECK(esp_wifi_scan_stop(), "scan stop");
    vTaskDelay(pdMS_TO_TICKS(200));
    esp_wifi_clear_ap_list();

    // Station getters and small setters.
    int rssi = 0;
    CAND_CHECK(esp_wifi_sta_get_rssi(&rssi), "sta rssi");
    printf("CAND tsf nonzero=%d\n", esp_wifi_get_tsf_time(WIFI_IF_STA) != 0);
    CAND_CHECK(esp_wifi_set_rssi_threshold(-95), "rssi threshold");
    CAND_CHECK(esp_wifi_set_inactive_time(WIFI_IF_STA, 12), "set inactive time");
    uint16_t inactive = 0;
    CAND_CHECK(esp_wifi_get_inactive_time(WIFI_IF_STA, &inactive), "get inactive time");
    printf("CAND inactive=%u\n", inactive);
    CAND_CHECK(esp_wifi_set_dynamic_cs(true), "dynamic cs on");
    vTaskDelay(pdMS_TO_TICKS(300));
    CAND_CHECK(esp_wifi_set_dynamic_cs(false), "dynamic cs off");
    uint32_t mask = 0;
    CAND_CHECK(esp_wifi_get_event_mask(&mask), "get event mask");
    CAND_CHECK(esp_wifi_set_event_mask(mask), "set event mask");
    int8_t power = 0;
    CAND_CHECK(esp_wifi_get_max_tx_power(&power), "get max tx power");
    // Lower only (quarter dBm): never above the rig cap compiled into phy_init_data.
    CAND_CHECK(esp_wifi_set_max_tx_power(power > 36 ? 36 : power), "set max tx power");
    int8_t lowered = 0;
    CAND_CHECK(esp_wifi_get_max_tx_power(&lowered), "get lowered tx power");
    printf("CAND max tx power=%d lowered=%d\n", power, lowered);

    // Power save: maximum modem sleep, then the force-wakeup pair.
    CAND_CHECK(esp_wifi_set_ps(WIFI_PS_MAX_MODEM), "ps max modem");
    vTaskDelay(pdMS_TO_TICKS(1500));
    CAND_CHECK(esp_wifi_force_wakeup_acquire(), "force wakeup acquire");
    vTaskDelay(pdMS_TO_TICKS(100));
    CAND_CHECK(esp_wifi_force_wakeup_release(), "force wakeup release");
    CAND_CHECK(esp_wifi_set_ps(WIFI_PS_NONE), "ps none");

    // Promiscuous receive while associated: management and data, receive only.
    wifi_promiscuous_filter_t filter = {.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_DATA};
    wifi_promiscuous_filter_t ctrl = {.filter_mask = WIFI_PROMIS_CTRL_FILTER_MASK_ACK};
    CAND_CHECK(esp_wifi_set_promiscuous_rx_cb(cand_promisc_cb), "promiscuous cb");
    CAND_CHECK(esp_wifi_set_promiscuous_filter(&filter), "promiscuous filter");
    CAND_CHECK(esp_wifi_set_promiscuous_ctrl_filter(&ctrl), "promiscuous ctrl filter");
    CAND_CHECK(esp_wifi_set_promiscuous(true), "promiscuous on");
    bool on = false;
    CAND_CHECK(esp_wifi_get_promiscuous(&on), "get promiscuous");
    vTaskDelay(pdMS_TO_TICKS(1000));
    CAND_CHECK(esp_wifi_set_promiscuous(false), "promiscuous off");
    printf("CAND promiscuous on=%d heard=%d\n", on, cand_promisc_frames > 0);
    printf("CANDINFO promiscuous frames=%u\n", cand_promisc_frames);

    // Remain on the home channel, then one vendor action frame to the rig AP on that channel.
    cand_roc_done = false;
    wifi_roc_req_t roc = {.ifx = WIFI_IF_STA, .type = WIFI_ROC_REQ, .channel = C3_SCAN_CHANNEL,
                          .wait_time_ms = 100, .rx_cb = cand_action_rx_cb, .done_cb = cand_roc_done_cb};
    CAND_CHECK(esp_wifi_remain_on_channel(&roc), "remain on channel");
    for (unsigned i = 0; i < 20 && !cand_roc_done; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    printf("CAND roc done=%d\n", cand_roc_done);
    static const uint8_t action_body[] = {127, 0x02, 0x43, 0x33, 0x01, 'c', 'a', 'n', 'd'};
    wifi_action_tx_req_t *action = calloc(1, sizeof *action + sizeof action_body);
    ESP_RETURN_ON_FALSE(action, ESP_ERR_NO_MEM, "cand", "action alloc");
    action->ifx = WIFI_IF_STA;
    memcpy(action->dest_mac, bssid, 6);
    memcpy(action->bssid, bssid, 6);
    action->type = WIFI_OFFCHAN_TX_REQ;
    action->channel = C3_SCAN_CHANNEL;
    action->wait_time_ms = 50;
    action->rx_cb = cand_action_rx_cb;
    action->data_len = sizeof action_body;
    memcpy(action->data, action_body, sizeof action_body);
    esp_err_t action_err = esp_wifi_action_tx_req(action);
    free(action);
    printf("CAND action tx err=0x%x\n", (unsigned)action_err);
    ESP_RETURN_ON_ERROR(action_err, "cand", "action tx");
    vTaskDelay(pdMS_TO_TICKS(300));

    // ESP-NOW: one unencrypted frame to the rig AP on the home channel.
    cand_now_sent = false;
    CAND_CHECK(esp_now_init(), "espnow init");
    CAND_CHECK(esp_now_register_send_cb(cand_now_send_cb), "espnow send cb");
    esp_now_peer_info_t peer = {.channel = 0, .ifidx = WIFI_IF_STA, .encrypt = false};
    memcpy(peer.peer_addr, bssid, 6);
    CAND_CHECK(esp_now_add_peer(&peer), "espnow add peer");
    esp_now_peer_num_t peers;
    CAND_CHECK(esp_now_get_peer_num(&peers), "espnow peer num");
    static const uint8_t now_body[] = "c3-candidates";
    CAND_CHECK(esp_now_send(bssid, now_body, sizeof now_body), "espnow send");
    for (unsigned i = 0; i < 20 && !cand_now_sent; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    CAND_CHECK(esp_now_del_peer(bssid), "espnow del peer");
    CAND_CHECK(esp_now_deinit(), "espnow deinit");
    printf("CAND espnow peers=%d sent=%d\n", peers.total_num, cand_now_sent);

    // One raw probe request for the rig's own SSID (esp_wifi_80211_tx), on the home channel.
    uint8_t mac[6];
    CAND_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "sta mac");
    uint8_t frame[24 + 2 + 32 + 6] = {0x40, 0x00, 0, 0, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    memcpy(frame + 10, mac, 6);
    memcpy(frame + 16, bssid, 6);
    size_t ssid_len = strlen((const char *)station->sta.ssid);
    frame[24] = 0;
    frame[25] = ssid_len;
    memcpy(frame + 26, station->sta.ssid, ssid_len);
    static const uint8_t rates[] = {1, 4, 0x82, 0x84, 0x8b, 0x96};
    memcpy(frame + 26 + ssid_len, rates, sizeof rates);
    cand_raw_done = false;
    CAND_CHECK(esp_wifi_register_80211_tx_cb(cand_raw_tx_cb), "raw tx cb");
    CAND_CHECK(esp_wifi_80211_tx(WIFI_IF_STA, frame, 26 + ssid_len + sizeof rates, true), "raw tx");
    for (unsigned i = 0; i < 20 && !cand_raw_done; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    CAND_CHECK(esp_wifi_register_80211_tx_cb(NULL), "raw tx cb off");
    printf("CAND raw tx done=%d\n", cand_raw_done);

    // Country: the same channel set under an explicit code, then back to the default "01".
    CAND_CHECK(esp_wifi_set_country_code("US", false), "country US");
    char cc[3] = {0};
    CAND_CHECK(esp_wifi_get_country_code(cc), "get country US");
    CAND_CHECK(esp_wifi_set_country_code("01", false), "country 01");
    printf("CAND country set=%.2s\n", cc);

    // The data receive hook esp_netif installs (esp_wifi_internal_reg_rxcb), for one second.
    CAND_CHECK(esp_wifi_internal_reg_rxcb(WIFI_IF_STA, cand_sta_rxcb), "sta rxcb");
    vTaskDelay(pdMS_TO_TICKS(1000));
    CAND_CHECK(esp_wifi_internal_reg_rxcb(WIFI_IF_STA, NULL), "sta rxcb off");
    printf("CANDINFO sta rx frames=%u\n", cand_rx_frames);

    // A remain-on-channel request cancelled early.
    cand_roc_done = false;
    roc.wait_time_ms = 1000;
    CAND_CHECK(esp_wifi_remain_on_channel(&roc), "long remain on channel");
    vTaskDelay(pdMS_TO_TICKS(100));
    roc.type = WIFI_ROC_CANCEL;
    CAND_CHECK(esp_wifi_remain_on_channel(&roc), "cancel remain on channel");
    for (unsigned i = 0; i < 30 && !cand_roc_done; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    printf("CAND roc cancel done=%d\n", cand_roc_done);
    vTaskDelay(pdMS_TO_TICKS(300));
    puts("CAND sta workloads passed");
    return ESP_OK;
}

#ifdef C3_CANDIDATE2_WORKLOADS
// Second candidate batch (evidence/candidates-02). "CANDHOST <action> peer=<mac>"
// lines ask capture-passive-pair.py's HostActions for a host-side step on the rig's own AP:
// AP-to-board data, a DELBA, an SA Query, a BSS transition request, a broadcast deauth. The
// board then waits a fixed time, so retail and source print the same CAND lines whatever the
// host did; counts that depend on the air go on CANDINFO lines.
// Radio rules: the board's data frames go to the rig AP only, on C3_SCAN_CHANNEL, at the
// rig's TX cap, through the ordinary esp_netif TX entry points.
static volatile unsigned cand2_refs, cand2_frees;
static void cand2_buf_ref(void *netstack_buf)
{
    (void)netstack_buf;
    cand2_refs++;
}

static void cand2_buf_free(void *netstack_buf)
{
    (void)netstack_buf;
    cand2_frees++;
}

static void cand2_host(const char *action, const uint8_t mac[6])
{
    printf("CANDHOST %s peer=%02x:%02x:%02x:%02x:%02x:%02x\n", action,
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

static volatile unsigned cand2_roc_actions;
static int cand2_roc_rx_cb(uint8_t *hdr, uint8_t *payload, size_t len, uint8_t channel)
{
    (void)hdr; (void)payload; (void)len; (void)channel;
    cand2_roc_actions++;
    return 0;
}

// Data frames to the rig AP (local experimental EtherType 0x88b5), at most `count`, paced
// so the TX queue never runs dry or overflows for long.
static unsigned cand2_uplink(const uint8_t ap[6], const uint8_t mac[6], unsigned count, unsigned ms)
{
    static uint8_t frame[14 + 1000];
    memcpy(frame, ap, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    memcpy(frame + 14, "c3-candidates-02", 16);
    unsigned sent = 0;
    TickType_t start = xTaskGetTickCount();
    while (sent < count && xTaskGetTickCount() - start < pdMS_TO_TICKS(ms)) {
        if (esp_wifi_internal_tx(WIFI_IF_STA, frame, sizeof frame) == ESP_OK) {
            sent++;
            if (sent % 8 == 0) {
                vTaskDelay(1);
            }
        } else {
            vTaskDelay(2);
        }
    }
    return sent;
}

static bool cand2_wait_disconnect(unsigned tenths)
{
    for (unsigned i = 0; i < tenths && sta_disconnect_reason < 0; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return sta_disconnect_reason >= 0;
}

static esp_err_t cand2_sta_workloads(const wifi_config_t *station)
{
    const uint8_t *ap = station->sta.bssid;
    uint8_t mac[6];
    CAND_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "cand2 sta mac");

    // esp_netif's zero-copy TX: register the netstack buffer callbacks, send by reference.
    static uint8_t by_ref[14 + 64];
    memcpy(by_ref, ap, 6);
    memcpy(by_ref + 6, mac, 6);
    by_ref[12] = 0x88;
    by_ref[13] = 0xb5;
    CAND_CHECK(esp_wifi_internal_reg_netstack_buf_cb(cand2_buf_ref, cand2_buf_free), "netstack buf cb");
    unsigned by_ref_ok = 0;
    for (unsigned i = 0; i < 4; i++) {
        by_ref_ok += esp_wifi_internal_tx_by_ref(WIFI_IF_STA, by_ref, sizeof by_ref, by_ref) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    vTaskDelay(pdMS_TO_TICKS(300));
    printf("CAND tx by ref sent=%u\n", by_ref_ok);
    printf("CANDINFO tx by ref refs=%u frees=%u\n", cand2_refs, cand2_frees);

    // A-MPDU both ways: board-to-AP data starts the board's TX block-ack session (ADDBA
    // request, response, BAR); AP-to-board data makes the AP's mac80211 open one towards
    // the board (ADDBA request received, RX reorder, BAR received).
    CAND_CHECK(esp_wifi_internal_reg_rxcb(WIFI_IF_STA, cand_sta_rxcb), "cand2 rxcb");
    cand_rx_frames = 0;
    unsigned up1 = cand2_uplink(ap, mac, 1500, 2500);
    cand2_host("traffic", mac);  // the host sends for 4 s
    unsigned up2 = cand2_uplink(ap, mac, 2000, 4500);
    vTaskDelay(pdMS_TO_TICKS(500));
    printf("CANDINFO ampdu uplink=%u+%u downlink rx=%u\n", up1, up2, cand_rx_frames);
    cand2_host("agg", mac);
    vTaskDelay(pdMS_TO_TICKS(500));
    // The AP tears its TX session down (DELBA to the board), then more data reopens it.
    cand2_host("delba", mac);
    vTaskDelay(pdMS_TO_TICKS(800));
    cand2_host("traffic", mac);
    unsigned up3 = cand2_uplink(ap, mac, 600, 4500);
    vTaskDelay(pdMS_TO_TICKS(500));
    printf("CANDINFO ampdu second uplink=%u downlink rx=%u\n", up3, cand_rx_frames);
    // Idle so the board's own sessions age out (ieee80211_ampdu_age_handle, DELBA sent).
    vTaskDelay(pdMS_TO_TICKS(6000));
    CAND_CHECK(esp_wifi_internal_reg_rxcb(WIFI_IF_STA, NULL), "cand2 rxcb off");
    puts("CAND ampdu traffic done");

    // Action frames from the AP: a BSS transition request and (PMF profiles) an SA Query,
    // once while associated and once during a remain-on-channel with an action RX callback.
    cand2_host("bss-tm", mac);
    vTaskDelay(pdMS_TO_TICKS(800));
    cand2_host("sa-query", mac);
    vTaskDelay(pdMS_TO_TICKS(800));
    cand_roc_done = false;
    cand2_roc_actions = 0;
    wifi_roc_req_t roc = {.ifx = WIFI_IF_STA, .type = WIFI_ROC_REQ, .channel = C3_SCAN_CHANNEL,
                          .wait_time_ms = 1500, .rx_cb = cand2_roc_rx_cb, .done_cb = cand_roc_done_cb};
    CAND_CHECK(esp_wifi_remain_on_channel(&roc), "cand2 remain on channel");
    vTaskDelay(pdMS_TO_TICKS(100));
    cand2_host("sa-query", mac);
    cand2_host("bss-tm", mac);
    for (unsigned i = 0; i < 40 && !cand_roc_done; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    printf("CAND cand2 roc done=%d\n", cand_roc_done);
    printf("CANDINFO roc action frames=%u\n", cand2_roc_actions);
    vTaskDelay(pdMS_TO_TICKS(300));

#if defined(C3_AP_SECURITY_WPA3_TRANSITION_PMF) || defined(C3_AP_SECURITY_WPA3_SAE) || defined(C3_AP_SECURITY_OWE)
    // A BIP-protected broadcast deauthentication from the rig's own AP, then reconnect.
    sta_disconnect_reason = -1;
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_sta_disconnected, NULL),
                        "cand2", "disconnected handler");
    cand2_host("bcast-deauth", mac);
    bool dropped = cand2_wait_disconnect(40);
    printf("CANDINFO bcast deauth disconnected=%d reason=%d\n", dropped, sta_disconnect_reason);
    if (!dropped) {
        CAND_CHECK(esp_wifi_disconnect(), "cand2 disconnect");
        cand2_wait_disconnect(50);
    }
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_sta_disconnected);
    sta_connected = false;
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_sta_connected, NULL),
                        "cand2", "connected handler");
    CAND_CHECK(esp_wifi_connect(), "cand2 reconnect");
    bool connected = wait_flag(&sta_connected, 150);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_sta_connected);
    printf("CAND cand2 reconnected=%d\n", connected);
    ESP_RETURN_ON_FALSE(connected, ESP_FAIL, "cand2", "no reconnect after the broadcast deauth");
    vTaskDelay(pdMS_TO_TICKS(500));
#endif
    puts("CAND cand2 sta workloads passed");
    return ESP_OK;
}
#endif

#ifdef C3_CANDIDATE3_WORKLOADS
#include "freertos/queue.h"
// Third candidate batch (evidence/candidates-03): steps that need a peer. A second
// C3 board running fixtures/candidates-03/peer answers ESP-NOW and is an FTM responder; the
// wpa2-hostapd rig AP profile (security_ap.py) adds WPS PBC, a PEAP EAP server and channel
// switch announcements, driven by CANDHOST lines. CAND lines stay deterministic; anything
// that depends on the air goes on CANDINFO lines.
// Radio rules: the board talks only to the rig AP and the peer's locally administered MACs,
// on C3_SCAN_CHANNEL (CSA: the rig AP's announced second rig channel), at the rig's TX cap.
// WPS scans are held to the rig channel with a one-channel manual country.
static void cand3_host(const char *action, const uint8_t mac[6])
{
    printf("CANDHOST %s peer=%02x:%02x:%02x:%02x:%02x:%02x\n", action,
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

#if defined(C3_PEER_STA_MAC_BYTES)
static const uint8_t cand3_peer[6] = {C3_PEER_STA_MAC_BYTES};
static const uint8_t cand3_pmk[16] = "c3-cand3-pmk-01";
static const uint8_t cand3_lmk[16] = "c3-cand3-lmk-01";
static QueueHandle_t cand3_inbox;
typedef struct {
    int len;
    char text[32];
} cand3_message_t;

static void cand3_now_recv(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    if (memcmp(info->src_addr, cand3_peer, 6) != 0 || len <= 0) {
        return;
    }
    cand3_message_t message = {.len = len < 31 ? len : 31};
    memcpy(message.text, data, message.len);
    xQueueSend(cand3_inbox, &message, 0);
}

// Send `text` to the peer and wait for `text`-ack; up to three tries (the air can drop one).
static int cand3_now_exchange(const char *text)
{
    char want[40];
    snprintf(want, sizeof want, "%s-ack", text);
    for (unsigned attempt = 0; attempt < 3; attempt++) {
        cand_now_sent = false;
        if (esp_now_send(cand3_peer, (const uint8_t *)text, strlen(text) + 1) != ESP_OK) {
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }
        cand3_message_t message;
        TickType_t start = xTaskGetTickCount();
        while (xTaskGetTickCount() - start < pdMS_TO_TICKS(700)) {
            if (xQueueReceive(cand3_inbox, &message, pdMS_TO_TICKS(50)) == pdTRUE) {
                message.text[message.len] = 0;
                if (strcmp(message.text, want) == 0) {
                    printf("CANDINFO espnow %s attempts=%u\n", text, attempt + 1);
                    return 1;
                }
            }
        }
    }
    return 0;
}

static esp_err_t cand3_espnow(void)
{
    cand3_inbox = xQueueCreate(8, sizeof(cand3_message_t));
    ESP_RETURN_ON_FALSE(cand3_inbox, ESP_ERR_NO_MEM, "cand3", "inbox");
    CAND_CHECK(esp_now_init(), "cand3 espnow init");
    CAND_CHECK(esp_now_register_recv_cb(cand3_now_recv), "cand3 espnow recv cb");
    CAND_CHECK(esp_now_register_send_cb(cand_now_send_cb), "cand3 espnow send cb");
    CAND_CHECK(esp_now_set_pmk(cand3_pmk), "cand3 espnow pmk");
    esp_now_peer_info_t peer = {.channel = 0, .ifidx = WIFI_IF_STA, .encrypt = false};
    memcpy(peer.peer_addr, cand3_peer, 6);
    CAND_CHECK(esp_now_add_peer(&peer), "cand3 espnow add peer");
    int hello = cand3_now_exchange("c3n hello");
    int encrypt = cand3_now_exchange("c3n encrypt");
    // The peer now holds this board as an encrypted peer; do the same here.
    peer.encrypt = true;
    memcpy(peer.lmk, cand3_lmk, 16);
    CAND_CHECK(esp_now_mod_peer(&peer), "cand3 espnow encrypt peer");
    esp_now_peer_num_t peers;
    CAND_CHECK(esp_now_get_peer_num(&peers), "cand3 espnow peer num");
    vTaskDelay(pdMS_TO_TICKS(100));
    int secret = cand3_now_exchange("c3n secret");
    int bye = cand3_now_exchange("c3n bye");
    CAND_CHECK(esp_now_del_peer(cand3_peer), "cand3 espnow del peer");
    CAND_CHECK(esp_now_unregister_recv_cb(), "cand3 espnow recv cb off");
    CAND_CHECK(esp_now_deinit(), "cand3 espnow deinit");
    vQueueDelete(cand3_inbox);
    printf("CAND espnow peer hello=%d encrypt=%d secret=%d bye=%d encrypted peers=%d\n", hello, encrypt,
           secret, bye, peers.encrypt_num);
    ESP_RETURN_ON_FALSE(hello && secret, ESP_FAIL, "cand3", "the ESP-NOW peer did not answer");
    return ESP_OK;
}
#endif

#if defined(C3_PEER_AP_MAC_BYTES) && defined(CONFIG_ESP_WIFI_FTM_INITIATOR_SUPPORT)
static volatile bool cand3_ftm_done;
static wifi_event_ftm_report_t cand3_ftm_report;
static void cand3_on_ftm(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)id;
    cand3_ftm_report = *(const wifi_event_ftm_report_t *)data;
    cand3_ftm_done = true;
}

// One FTM session with the peer's responder SoftAP on the home channel: complete, then one
// ended early by the initiator.
static esp_err_t cand3_ftm(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_FTM_REPORT, cand3_on_ftm, NULL),
                        "cand3", "ftm handler");
    wifi_ftm_initiator_cfg_t cfg = {.resp_mac = {C3_PEER_AP_MAC_BYTES}, .channel = C3_SCAN_CHANNEL,
                                    .frm_count = 16, .burst_period = 2};
    int sessions = 0, success = 0;
    for (unsigned attempt = 0; attempt < 3 && !success; attempt++) {
        cand3_ftm_done = false;
        CAND_CHECK(esp_wifi_ftm_initiate_session(&cfg), "cand3 ftm initiate");
        for (unsigned i = 0; i < 80 && !cand3_ftm_done; i++) {
            vTaskDelay(pdMS_TO_TICKS(100));
        }
        sessions += cand3_ftm_done;
        success = cand3_ftm_done && cand3_ftm_report.status == FTM_STATUS_SUCCESS;
        printf("CANDINFO ftm attempt=%u done=%d status=%d rtt_est=%" PRIu32 " dist_cm=%" PRIu32 " entries=%u\n",
               attempt + 1, cand3_ftm_done, cand3_ftm_report.status, cand3_ftm_report.rtt_est,
               cand3_ftm_report.dist_est, cand3_ftm_report.ftm_report_num_entries);
        if (cand3_ftm_done && cand3_ftm_report.ftm_report_num_entries) {
            uint8_t entries = cand3_ftm_report.ftm_report_num_entries;
            wifi_ftm_report_entry_t *report = calloc(entries, sizeof *report);
            if (report) {
                printf("CANDINFO ftm get report err=0x%x\n", (unsigned)esp_wifi_ftm_get_report(report, entries));
                free(report);
            }
        }
        if (!cand3_ftm_done) {
            esp_wifi_ftm_end_session();
            vTaskDelay(pdMS_TO_TICKS(300));
        }
    }
    printf("CAND ftm session success=%d\n", success);
    // A second session the initiator ends early.
    cand3_ftm_done = false;
    cfg.frm_count = 32;
    cfg.burst_period = 10;
    CAND_CHECK(esp_wifi_ftm_initiate_session(&cfg), "cand3 ftm initiate again");
    vTaskDelay(pdMS_TO_TICKS(150));
    esp_err_t ended = esp_wifi_ftm_end_session();
    for (unsigned i = 0; i < 30 && !cand3_ftm_done; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CANDINFO ftm end session err=0x%x done=%d status=%d\n", (unsigned)ended, cand3_ftm_done,
           cand3_ftm_report.status);
    vTaskDelay(pdMS_TO_TICKS(300));
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_FTM_REPORT, cand3_on_ftm);
    puts("CAND ftm done");
    ESP_RETURN_ON_FALSE(success, ESP_FAIL, "cand3", "no FTM session with the peer");
    return ESP_OK;
}
#endif

#if defined(C3_AP_SECURITY_WPA2_HOSTAPD)
#include "esp_wps.h"
#include "esp_eap_client.h"

static bool cand3_wait_connected(const wifi_config_t *station, unsigned tenths)
{
    wifi_ap_record_t record;
    for (unsigned i = 0; i < tenths; i++) {
        if (esp_wifi_sta_get_ap_info(&record) == ESP_OK && sta_connected &&
                memcmp(record.bssid, station->sta.bssid, 6) == 0) {
            return true;
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return false;
}

static void cand3_on_connected(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    sta_connected = id == WIFI_EVENT_STA_CONNECTED;
}

static void cand3_disconnect(void)
{
    esp_wifi_disconnect();
    for (unsigned i = 0; i < 50 && sta_connected; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    vTaskDelay(pdMS_TO_TICKS(300));
}

// Back on the rig AP with the build's own PSK configuration.
static esp_err_t cand3_reconnect(const wifi_config_t *station, const char *what)
{
    wifi_config_t config = *station;
    CAND_CHECK(esp_wifi_set_config(WIFI_IF_STA, &config), what);
    sta_connected = false;
    esp_wifi_connect();
    bool connected = cand3_wait_connected(station, 200);
    printf("CAND %s connected=%d\n", what, connected);
    ESP_RETURN_ON_FALSE(connected, ESP_FAIL, "cand3", "%s: no connection", what);
    vTaskDelay(pdMS_TO_TICKS(500));
    return ESP_OK;
}

static volatile int cand3_wps_event = -1;
static void cand3_on_wps(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    cand3_wps_event = id;
}

// CSA from the rig AP: hostapd announces its second rig channel, the board follows, then back.
static uint8_t cand3_channel(void)
{
    uint8_t primary = 0;
    wifi_second_chan_t secondary;
    esp_wifi_get_channel(&primary, &secondary);
    return primary;
}

static esp_err_t cand3_csa(const wifi_config_t *station, const uint8_t mac[6])
{
    const uint8_t other = C3_SCAN_CHANNEL == 6 ? 1 : 6;
    cand3_host("csa", mac);
    bool moved = false;
    for (unsigned i = 0; i < 100 && !moved; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        moved = cand3_channel() == other;
    }
    printf("CAND csa followed=%d\n", moved);
    vTaskDelay(pdMS_TO_TICKS(1500));
    cand3_host("csa-back", mac);
    bool back = false;
    for (unsigned i = 0; i < 100 && !back; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        back = cand3_channel() == C3_SCAN_CHANNEL;
    }
    printf("CAND csa returned=%d\n", back);
    vTaskDelay(pdMS_TO_TICKS(1000));
    wifi_ap_record_t record;
    bool associated = esp_wifi_sta_get_ap_info(&record) == ESP_OK && sta_connected;
    printf("CANDINFO csa still associated=%d\n", associated);
    if (!associated) {
        ESP_RETURN_ON_ERROR(cand3_reconnect(station, "csa reconnect"), "cand3", "csa reconnect");
    }
    ESP_RETURN_ON_FALSE(moved && back, ESP_FAIL, "cand3", "the board did not follow the CSA");
    return ESP_OK;
}

// WPS push button with hostapd's internal registrar, scans held to the rig channel.
static esp_err_t cand3_wps(const wifi_config_t *station, const uint8_t mac[6])
{
    wifi_country_t saved;
    CAND_CHECK(esp_wifi_get_country(&saved), "cand3 get country");
    wifi_country_t one = {.cc = "01", .schan = C3_SCAN_CHANNEL, .nchan = 1, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    CAND_CHECK(esp_wifi_set_country(&one), "cand3 one-channel country");
    cand3_disconnect();
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_SUCCESS, cand3_on_wps, NULL), "cand3", "wps");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_FAILED, cand3_on_wps, NULL), "cand3", "wps");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_TIMEOUT, cand3_on_wps, NULL), "cand3", "wps");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_PBC_OVERLAP, cand3_on_wps, NULL), "cand3", "wps");
    cand3_host("wps-pbc", mac);
    vTaskDelay(pdMS_TO_TICKS(1000));
    esp_wps_config_t config = WPS_CONFIG_INIT_DEFAULT(WPS_TYPE_PBC);
    cand3_wps_event = -1;
    CAND_CHECK(esp_wifi_wps_enable(&config), "cand3 wps enable");
    CAND_CHECK(esp_wifi_wps_start(), "cand3 wps start");
    for (unsigned i = 0; i < 450 && cand3_wps_event < 0; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    int event = cand3_wps_event;
    CAND_CHECK(esp_wifi_wps_disable(), "cand3 wps disable");
    printf("CAND wps success=%d\n", event == WIFI_EVENT_STA_WPS_ER_SUCCESS);
    printf("CANDINFO wps event=%d\n", event);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_SUCCESS, cand3_on_wps);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_FAILED, cand3_on_wps);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_TIMEOUT, cand3_on_wps);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_WPS_ER_PBC_OVERLAP, cand3_on_wps);
    cand3_host("wps-cancel", mac);
    // The credentials WPS delivered are the rig's own SSID and PSK. The stack may already be
    // joining with them (its connected event can come before or after this point), so wait for
    // that first and only ask for a connection if none came.
    if (event == WIFI_EVENT_STA_WPS_ER_SUCCESS) {
        bool connected = cand3_wait_connected(station, 50);
        if (!connected) {
            esp_wifi_connect();
            connected = cand3_wait_connected(station, 150);
        }
        printf("CAND wps credential connected=%d\n", connected);
        cand3_disconnect();
    }
    CAND_CHECK(esp_wifi_set_country(&saved), "cand3 restore country");
    ESP_RETURN_ON_ERROR(cand3_reconnect(station, "wps reconnect"), "cand3", "wps reconnect");
    ESP_RETURN_ON_FALSE(event == WIFI_EVENT_STA_WPS_ER_SUCCESS, ESP_FAIL, "cand3", "WPS did not succeed");
    return ESP_OK;
}

// PEAP-MSCHAPv2 to hostapd's internal EAP server on the same BSS (WPA-PSK and WPA-EAP AKMs).
static esp_err_t cand3_enterprise(const wifi_config_t *station)
{
    static const char identity[] = "anonymous", user[] = "c3cand3", password[] = "c3cand3eap01";
    cand3_disconnect();
    CAND_CHECK(esp_eap_client_set_identity((const unsigned char *)identity, strlen(identity)), "cand3 eap identity");
    CAND_CHECK(esp_eap_client_set_username((const unsigned char *)user, strlen(user)), "cand3 eap username");
    CAND_CHECK(esp_eap_client_set_password((const unsigned char *)password, strlen(password)), "cand3 eap password");
    CAND_CHECK(esp_eap_client_set_disable_time_check(true), "cand3 eap time check");
    wifi_config_t config = *station;
    memset(config.sta.password, 0, sizeof config.sta.password);
    config.sta.threshold.authmode = WIFI_AUTH_WPA2_ENTERPRISE;
    CAND_CHECK(esp_wifi_set_config(WIFI_IF_STA, &config), "cand3 eap config");
    CAND_CHECK(esp_wifi_sta_enterprise_enable(), "cand3 enterprise enable");
    sta_connected = false;
    esp_wifi_connect();
    bool connected = cand3_wait_connected(station, 250);
    printf("CAND enterprise connected=%d\n", connected);
    vTaskDelay(pdMS_TO_TICKS(1000));
    cand3_disconnect();
    CAND_CHECK(esp_wifi_sta_enterprise_disable(), "cand3 enterprise disable");
    esp_eap_client_clear_identity();
    esp_eap_client_clear_username();
    esp_eap_client_clear_password();
    ESP_RETURN_ON_ERROR(cand3_reconnect(station, "enterprise reconnect"), "cand3", "enterprise reconnect");
    ESP_RETURN_ON_FALSE(connected, ESP_FAIL, "cand3", "no PEAP connection");
    return ESP_OK;
}
#endif

#if defined(C3_PEER_MESH)
#include "esp_mesh.h"
// ESP-WIFI-MESH with the peer board running fixtures/candidates-03/peer as a mesh node: this
// board is the fixed root (its router is the rig AP), the peer joins as a layer-2 child, and
// data goes both ways. Mesh ID, channel and mesh SoftAP stay on the rig channel; the mesh
// SoftAP takes only mesh children (no non-mesh stations) and no channel switch is allowed.
static const uint8_t cand3_mesh_id[6] = {0x02, 0x43, 0x33, 0x45, 0x58, 0x30};
static volatile bool cand3_mesh_parent, cand3_mesh_child;
static uint8_t cand3_mesh_child_mac[6];
static void cand3_on_mesh(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id == MESH_EVENT_PARENT_CONNECTED) {
        cand3_mesh_parent = true;
    } else if (id == MESH_EVENT_CHILD_CONNECTED) {
        memcpy(cand3_mesh_child_mac, ((const mesh_event_child_connected_t *)data)->mac, 6);
        cand3_mesh_child = true;
    } else if (id == MESH_EVENT_CHILD_DISCONNECTED) {
        cand3_mesh_child = false;
    }
}

// Wait up to `tenths` for a message starting with `want` from the child.
static bool cand3_mesh_expect(const char *want, unsigned tenths)
{
    static uint8_t buffer[64];
    for (unsigned i = 0; i < tenths; i++) {
        mesh_addr_t from;
        mesh_data_t data = {.data = buffer, .size = sizeof buffer - 1};
        int flag = 0;
        if (esp_mesh_recv(&from, &data, 100, &flag, NULL, 0) == ESP_OK) {
            buffer[data.size < sizeof buffer ? data.size : sizeof buffer - 1] = 0;
            if (strncmp((const char *)buffer, want, strlen(want)) == 0) {
                return true;
            }
        }
    }
    return false;
}

static esp_err_t cand3_mesh_body(const wifi_config_t *station);
static const wifi_config_t *cand3_mesh_station;
static volatile esp_err_t cand3_mesh_status;
static volatile bool cand3_mesh_finished;
static void cand3_mesh_task(void *arg)
{
    (void)arg;
    cand3_mesh_status = cand3_mesh_body(cand3_mesh_station);
    cand3_mesh_finished = true;
    vTaskDelete(NULL);
}

// esp_mesh_stop() needs more stack than the diagnostic's 4 KiB main task has (both images
// overflow it), so the mesh phase runs in its own task.
static esp_err_t cand3_mesh(const wifi_config_t *station)
{
    cand3_mesh_station = station;
    cand3_mesh_finished = false;
    ESP_RETURN_ON_FALSE(xTaskCreate(cand3_mesh_task, "cand3_mesh", 8192, NULL, 5, NULL) == pdPASS, ESP_ERR_NO_MEM,
                        "cand3", "mesh task");
    for (unsigned i = 0; i < 1500 && !cand3_mesh_finished; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    ESP_RETURN_ON_FALSE(cand3_mesh_finished, ESP_ERR_TIMEOUT, "cand3", "mesh task did not finish");
    return cand3_mesh_status;
}

static esp_err_t cand3_mesh_body(const wifi_config_t *station)
{
    esp_wifi_disconnect();
    vTaskDelay(pdMS_TO_TICKS(500));
    CAND_CHECK(esp_mesh_init(), "cand3 mesh init");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(MESH_EVENT, ESP_EVENT_ANY_ID, cand3_on_mesh, NULL), "cand3", "mesh");
    CAND_CHECK(esp_mesh_set_type(MESH_ROOT), "cand3 mesh root");
    CAND_CHECK(esp_mesh_fix_root(true), "cand3 mesh fix root");
    CAND_CHECK(esp_mesh_set_max_layer(2), "cand3 mesh max layer");
    CAND_CHECK(esp_mesh_disable_ps(), "cand3 mesh ps off");
    CAND_CHECK(esp_mesh_set_ap_assoc_expire(10), "cand3 mesh assoc expire");
    mesh_cfg_t cfg = MESH_INIT_CONFIG_DEFAULT();
    memcpy(cfg.mesh_id.addr, cand3_mesh_id, 6);
    cfg.channel = C3_SCAN_CHANNEL;
    cfg.router.ssid_len = strlen((const char *)station->sta.ssid);
    memcpy(cfg.router.ssid, station->sta.ssid, cfg.router.ssid_len);
    memcpy(cfg.router.password, station->sta.password, sizeof cfg.router.password);
    CAND_CHECK(esp_mesh_set_ap_authmode(WIFI_AUTH_WPA2_PSK), "cand3 mesh ap authmode");
#ifndef C3_MESH_CHILDREN
#define C3_MESH_CHILDREN 1
#endif
    cfg.mesh_ap.max_connection = C3_MESH_CHILDREN;  // C3 reach: more peer nodes as further root children
    cfg.mesh_ap.nonmesh_max_connection = 0;
    memcpy(cfg.mesh_ap.password, "c3cand3mesh01", 13);
    CAND_CHECK(esp_mesh_set_config(&cfg), "cand3 mesh config");
    cand3_mesh_parent = cand3_mesh_child = false;
    CAND_CHECK(esp_mesh_start(), "cand3 mesh start");
    CAND_CHECK(esp_wifi_set_max_tx_power(C3_MESH_TX_QDBM), "cand3 mesh tx power");
    for (unsigned i = 0; i < 300 && !cand3_mesh_parent; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CAND mesh root connected=%d root=%d\n", cand3_mesh_parent, esp_mesh_is_root());
    for (unsigned i = 0; i < 600 && !cand3_mesh_child; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CAND mesh child joined=%d\n", cand3_mesh_child);
#if C3_MESH_CHILDREN > 1
    // Further peer nodes join on their own schedule: wait for the routing table (root + children),
    // and report the count as info (radio timing, not behaviour).
    for (unsigned i = 0; i < 300 && esp_mesh_get_routing_table_size() < C3_MESH_CHILDREN + 1; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CANDINFO mesh routing table=%d of %d\n", esp_mesh_get_routing_table_size(), C3_MESH_CHILDREN + 1);
#endif
    bool up = cand3_mesh_child && cand3_mesh_expect("c3m up", 100);
    unsigned pongs = 0;
    for (unsigned n = 0; n < 4 && cand3_mesh_child; n++) {
        char text[24];
        snprintf(text, sizeof text, "c3m ping %u", n);
        mesh_addr_t to;
        memcpy(to.addr, cand3_mesh_child_mac, 6);
        mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN,
                            .tos = MESH_TOS_P2P};
        if (esp_mesh_send(&to, &data, MESH_DATA_P2P, NULL, 0) == ESP_OK) {
            snprintf(text, sizeof text, "c3m pong %u", n);
            pongs += cand3_mesh_expect(text, 30);
        }
    }
    bool joined = cand3_mesh_child;  // esp_mesh_stop() disconnects the child
    int table = esp_mesh_get_routing_table_size();
    printf("CAND mesh data up=%d pongs=%d routing=%d\n", up, pongs > 0, table);
    printf("CANDINFO mesh pongs=%u layer=%d\n", pongs, esp_mesh_get_layer());
    CAND_CHECK(esp_mesh_stop(), "cand3 mesh stop");
    esp_event_handler_unregister(MESH_EVENT, ESP_EVENT_ANY_ID, cand3_on_mesh);
    CAND_CHECK(esp_mesh_deinit(), "cand3 mesh deinit");
    ESP_RETURN_ON_FALSE(joined && pongs, ESP_FAIL, "cand3", "no mesh exchange with the peer");
    return ESP_OK;
}
#endif

static esp_err_t cand3_sta_workloads(const wifi_config_t *station)
{
    uint8_t mac[6];
    CAND_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "cand3 sta mac");
    (void)mac;
#if defined(C3_PEER_STA_MAC_BYTES)
    ESP_RETURN_ON_ERROR(cand3_espnow(), "cand3", "espnow");
#endif
#if defined(C3_PEER_AP_MAC_BYTES) && defined(CONFIG_ESP_WIFI_FTM_INITIATOR_SUPPORT)
    ESP_RETURN_ON_ERROR(cand3_ftm(), "cand3", "ftm");
#endif
#if defined(C3_AP_SECURITY_WPA2_HOSTAPD)
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, cand3_on_connected, NULL), "cand3", "c");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, cand3_on_connected, NULL), "cand3", "d");
    sta_connected = true;
    esp_err_t status = cand3_csa(station, mac);
    if (status == ESP_OK) {
        status = cand3_wps(station, mac);
    }
    if (status == ESP_OK) {
        status = cand3_enterprise(station);
    }
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, cand3_on_connected);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, cand3_on_connected);
    ESP_RETURN_ON_ERROR(status, "cand3", "hostapd steps");
#endif
#if defined(C3_PEER_MESH)
    // Last: the mesh takes the radio over; the SoftAP phase restarts Wi-Fi in AP mode after it.
    ESP_RETURN_ON_ERROR(cand3_mesh(station), "cand3", "mesh");
#endif
    puts("CAND cand3 sta workloads passed");
    return ESP_OK;
}
#endif

// SoftAP with the host station joined.
static esp_err_t cand_ap_workloads(void)
{
    static const uint8_t vendor_ie[] = {WIFI_VENDOR_IE_ELEMENT_ID, 7, 0x02, 0x43, 0x33, 0x02, 'c', 'a', 'n'};
    CAND_CHECK(esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_BEACON, WIFI_VND_IE_ID_0, vendor_ie), "beacon ie on");
    CAND_CHECK(esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_PROBE_RESP, WIFI_VND_IE_ID_1, vendor_ie),
               "probe resp ie on");
    vTaskDelay(pdMS_TO_TICKS(600));
    CAND_CHECK(esp_wifi_set_vendor_ie(false, WIFI_VND_IE_TYPE_BEACON, WIFI_VND_IE_ID_0, vendor_ie), "beacon ie off");
    CAND_CHECK(esp_wifi_set_vendor_ie(false, WIFI_VND_IE_TYPE_PROBE_RESP, WIFI_VND_IE_ID_1, vendor_ie),
               "probe resp ie off");
    uint16_t inactive = 0;
    CAND_CHECK(esp_wifi_set_inactive_time(WIFI_IF_AP, 30), "ap set inactive time");
    CAND_CHECK(esp_wifi_get_inactive_time(WIFI_IF_AP, &inactive), "ap get inactive time");
    printf("CAND ap tsf nonzero=%d inactive=%u\n", esp_wifi_get_tsf_time(WIFI_IF_AP) != 0, inactive);
    cand_promisc_frames = 0;
    CAND_CHECK(esp_wifi_set_promiscuous(true), "ap promiscuous on");
    vTaskDelay(pdMS_TO_TICKS(500));
    CAND_CHECK(esp_wifi_set_promiscuous(false), "ap promiscuous off");
    printf("CANDINFO ap promiscuous frames=%u\n", cand_promisc_frames);
    puts("CAND ap workloads passed");
    return ESP_OK;
}
#endif

#ifdef C3_EXTRA_WORKLOADS
static volatile int sta_disconnect_reason = -1;

static void on_sta_disconnected(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)id;
    sta_disconnect_reason = ((const wifi_event_sta_disconnected_t *)data)->reason;
}

static bool wait_flag(volatile bool *flag, unsigned tenths)
{
    for (unsigned i = 0; i < tenths && !*flag; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return *flag;
}

// Extra STA paths while associated. Every line printed is deterministic so the
// retail and source serial logs can be compared line for line.
static esp_err_t sta_extra_workloads(const wifi_config_t *station)
{
    wifi_mode_t mode;
    uint8_t protocol = 0, primary = 0;
    wifi_bandwidth_t bandwidth;
    wifi_second_chan_t secondary = 0;  // esp_wifi_get_channel() writes only the low byte
    wifi_country_t country;
    wifi_ps_type_t ps;
    wifi_config_t current;
    uint16_t aid = 0;
    uint16_t inactive = 0;
    wifi_phy_mode_t phymode;
    ESP_RETURN_ON_ERROR(esp_wifi_get_mode(&mode), "extra", "mode");
    ESP_RETURN_ON_ERROR(esp_wifi_get_protocol(WIFI_IF_STA, &protocol), "extra", "protocol");
    ESP_RETURN_ON_ERROR(esp_wifi_get_bandwidth(WIFI_IF_STA, &bandwidth), "extra", "bandwidth");
    ESP_RETURN_ON_ERROR(esp_wifi_get_channel(&primary, &secondary), "extra", "channel");
    ESP_RETURN_ON_ERROR(esp_wifi_get_country(&country), "extra", "country");
    ESP_RETURN_ON_ERROR(esp_wifi_get_config(WIFI_IF_STA, &current), "extra", "config");
    ESP_RETURN_ON_ERROR(esp_wifi_sta_get_aid(&aid), "extra", "aid");
    ESP_RETURN_ON_ERROR(esp_wifi_get_inactive_time(WIFI_IF_STA, &inactive), "extra", "inactive");
    ESP_RETURN_ON_ERROR(esp_wifi_sta_get_negotiated_phymode(&phymode), "extra", "phymode");
    printf("RATE extra getters mode=%d protocol=0x%x bw=%d channel=%u/%d cc=%.2s schan=%u nchan=%u "
           "policy=%d ssid_match=%d bssid_set=%d aid=%u inactive=%u phymode=%d\n",
           mode, protocol, bandwidth, primary, secondary, country.cc, country.schan, country.nchan,
           country.policy, strcmp((const char *)current.sta.ssid, (const char *)station->sta.ssid) == 0,
           current.sta.bssid_set, aid, inactive, phymode);

    ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "extra", "ps on");
    vTaskDelay(pdMS_TO_TICKS(2000));
    ESP_RETURN_ON_ERROR(esp_wifi_get_ps(&ps), "extra", "ps get");
    ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_NONE), "extra", "ps off");
    printf("RATE extra power save passed ps=%d\n", ps);

    // Background active scan while associated: off-channel and return-home paths.
    wifi_scan_config_t scan = {
        .channel = C3_SCAN_CHANNEL,
        .scan_type = WIFI_SCAN_TYPE_ACTIVE,
    };
    ESP_RETURN_ON_ERROR(esp_wifi_scan_start(&scan, true), "extra", "scan");
    uint16_t count = 16;
    wifi_ap_record_t records[16];
    ESP_RETURN_ON_ERROR(esp_wifi_scan_get_ap_records(&count, records), "extra", "scan records");
    int found = 0;
    for (unsigned i = 0; i < count; i++) {
        found |= memcmp(records[i].bssid, station->sta.bssid, 6) == 0;
    }
    ESP_RETURN_ON_FALSE(found, ESP_FAIL, "extra", "controlled AP missing from the background scan");
    puts("RATE extra background scan passed found=1");

    sta_disconnect_reason = -1;
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_sta_disconnected, NULL),
                        "extra", "disconnected handler");
    ESP_RETURN_ON_ERROR(esp_wifi_disconnect(), "extra", "disconnect");
    for (unsigned i = 0; i < 50 && sta_disconnect_reason < 0; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_sta_disconnected);
    ESP_RETURN_ON_FALSE(sta_disconnect_reason >= 0, ESP_FAIL, "extra", "no disconnected event");
    printf("RATE extra disconnect passed reason=%d\n", sta_disconnect_reason);

    sta_connected = false;
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_sta_connected, NULL),
                        "extra", "connected handler");
    ESP_RETURN_ON_ERROR(esp_wifi_connect(), "extra", "reconnect");
    bool connected = wait_flag(&sta_connected, 100);
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_sta_connected);
    ESP_RETURN_ON_FALSE(connected, ESP_FAIL, "extra", "no reconnect");
    vTaskDelay(pdMS_TO_TICKS(500));
    puts("RATE extra reconnect passed");
#ifdef C3_CANDIDATE_WORKLOADS
    ESP_RETURN_ON_ERROR(cand_sta_workloads(station), "extra", "candidate STA workloads");
#endif
#ifdef C3_CANDIDATE2_WORKLOADS
    ESP_RETURN_ON_ERROR(cand2_sta_workloads(station), "extra", "candidate-02 STA workloads");
#endif
#ifdef C3_CANDIDATE3_WORKLOADS
    ESP_RETURN_ON_ERROR(cand3_sta_workloads(station), "extra", "candidate-03 STA workloads");
#endif
#ifdef C3_REACH_WORKLOADS
    extern esp_err_t reach_sta_workloads(const wifi_config_t *station);  // reach_workloads.c
    ESP_RETURN_ON_ERROR(reach_sta_workloads(station), "extra", "reach STA workloads");
#endif
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIOS
#ifdef C3_MESH_SCENARIO_QS5T  /* QUEUE-2 S5 TX steering (2026-12-23): scenario qs5 without a manual parent */
#define C3_MESH_SCENARIO_QS5 1
#define C3_QS5_TXSTEER 1
#endif
#include "esp_mesh.h"
#include "esp_timer.h"
#define SCEN_CHECK(call, what) do { esp_err_t scen_err = (call); \
        printf("CAND %s err=0x%x\n", what, (unsigned)scen_err); \
        ESP_RETURN_ON_ERROR(scen_err, "scen", "%s", what); } while (0)
// Opt-in two-node ESP-WIFI-MESH scenarios (evidence/c3-snowball-08, coordinator-approved plan of
// 2026-12-18). This replaces the whole AP-based diagnostic: no rig AP, no scan, no beacon capture.
// The board is the fixed root of a mesh whose ID, mesh-AP password and (nonexistent) router SSID are
// random per round and come from the build environment (never committed); the only other node is
// the peer board (targets/esp32c3/wifi-peer, C3_PEER_MESH with C3_PEER_MESH_ID). Channel 1 only, no
// channel switch, TX capped at C3_MESH_SCEN_TX_DBM (<= 10) and read back.
// Scenario a: child join, data both ways, graceful leave and rejoin, abrupt leave (peer reset) and
// rejoin. Lines that depend on radio timing are CANDINFO; CAND lines must match retail.
static const uint8_t scen_mesh_id[6] = {C3_MESH_SCEN_ID_BYTES};
static volatile unsigned scen_child_joins, scen_child_leaves;
static volatile bool scen_child;
static uint8_t scen_child_mac[6];
static volatile bool scen_parent;
static volatile int64_t scen_no_parent_us, scen_lost_us;
static volatile int scen_no_parent_scans;
static volatile unsigned scen_parent_joins, scen_parent_losses, scen_no_parent;
static volatile unsigned scen_event_count[48];
static void scen_on_mesh(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id >= 0 && id < 48) {
        scen_event_count[id]++;
    }
    if (id == MESH_EVENT_PARENT_CONNECTED) {
        scen_parent = true;
        scen_parent_joins++;
    } else if (id == MESH_EVENT_PARENT_DISCONNECTED) {
        if (scen_parent) {
            scen_lost_us = esp_timer_get_time();
        }
        scen_parent = false;
        scen_parent_losses++;
    } else if (id == MESH_EVENT_NO_PARENT_FOUND) {
        scen_no_parent++;
        if (scen_no_parent == 1) {
            scen_no_parent_us = esp_timer_get_time();
            scen_no_parent_scans = ((const mesh_event_no_parent_found_t *)data)->scan_times;
        }
    } else if (id == MESH_EVENT_CHILD_CONNECTED) {
        memcpy(scen_child_mac, ((const mesh_event_child_connected_t *)data)->mac, 6);
        scen_child = true;
        scen_child_joins++;
    } else if (id == MESH_EVENT_CHILD_DISCONNECTED) {
        scen_child = false;
        scen_child_leaves++;
    }
}

static bool scen_wait(volatile bool *flag, bool want, unsigned tenths)
{
    for (unsigned i = 0; i < tenths && *flag != want; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return *flag == want;
}

static bool scen_expect(const char *want, unsigned tenths)
{
    static uint8_t buffer[64];
    for (unsigned i = 0; i < tenths; i++) {
        mesh_addr_t from;
        mesh_data_t data = {.data = buffer, .size = sizeof buffer - 1};
        int flag = 0;
        if (esp_mesh_recv(&from, &data, 100, &flag, NULL, 0) == ESP_OK) {
            buffer[data.size] = 0;
            if (strcmp((char *)buffer, want) == 0) {
                return true;
            }
        }
    }
    return false;
}

static esp_err_t scen_send(const char *text)
{
    mesh_addr_t to;
    memcpy(to.addr, scen_child_mac, 6);
    mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN,
                        .tos = MESH_TOS_P2P};
    return esp_mesh_send(&to, &data, MESH_DATA_P2P, NULL, 0);
}

static unsigned scen_pings(unsigned base, unsigned count)
{
    unsigned pongs = 0;
    for (unsigned n = base; n < base + count && scen_child; n++) {
        char text[24];
        snprintf(text, sizeof text, "c3m ping %u", n);
        if (scen_send(text) == ESP_OK) {
            snprintf(text, sizeof text, "c3m pong %u", n);
            pongs += scen_expect(text, 30);
        }
    }
    return pongs;
}

static void scen_queries(const char *when)
{
    mesh_addr_t table[4];
    int size = 0, nodes = 0;
    esp_err_t err = esp_mesh_get_routing_table(table, sizeof table, &size);
    if (scen_child) {
        mesh_addr_t child;
        memcpy(child.addr, scen_child_mac, 6);
        esp_mesh_get_subnet_nodes_num(&child, &nodes);
    }
    mesh_tx_pending_t tx = {0};
    mesh_rx_pending_t rx = {0};
    esp_mesh_get_tx_pending(&tx);
    esp_mesh_get_rx_pending(&rx);
    printf("CANDINFO mesh %s routing err=0x%x size=%d total=%d subnet=%d layer=%d root=%d\n", when, (unsigned)err,
           size, esp_mesh_get_total_node_num(), nodes, esp_mesh_get_layer(), esp_mesh_is_root());
}

static esp_err_t mesh_scenario_a(void)
{
    // Child up, data both ways.
    bool joined = scen_wait(&scen_child, true, 900);
    printf("CAND scen-a child joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no child");
    bool up = scen_expect("c3m up", 100);
    unsigned pongs = scen_pings(0, 3);
    printf("CAND scen-a data pongs=%d\n", pongs > 0);
    printf("CANDINFO scen-a data up=%d\n", up);
    scen_queries("joined");
    // Graceful leave: the peer stops its mesh, waits, starts it again.
    printf("CAND scen-a leave soft err=0x%x\n", (unsigned)scen_send("c3m leave soft"));
    bool left = scen_wait(&scen_child, false, 300);
    scen_queries("after soft leave");
    bool back = scen_wait(&scen_child, true, 900);
    bool up2 = back && scen_expect("c3m up", 100);
    unsigned pongs2 = scen_pings(10, 3);
    printf("CAND scen-a soft left=%d rejoined=%d pongs=%d\n", left, back, pongs2 > 0);
    printf("CANDINFO scen-a soft up=%d\n", up2);
    // Abrupt leave: the peer resets without a word; the root notices by association expiry.
    printf("CAND scen-a leave hard err=0x%x\n", (unsigned)scen_send("c3m leave hard"));
    bool gone = scen_wait(&scen_child, false, 600);
    scen_queries("after hard leave");
    bool back2 = scen_wait(&scen_child, true, 1200);
    bool up3 = back2 && scen_expect("c3m up", 100);
    unsigned pongs3 = scen_pings(20, 3);
    printf("CAND scen-a hard left=%d rejoined=%d pongs=%d\n", gone, back2, pongs3 > 0);
    printf("CANDINFO scen-a hard up=%d\n", up3);
    scen_queries("end");
    printf("CANDINFO scen-a joins=%u leaves=%u\n", scen_child_joins, scen_child_leaves);
    ESP_RETURN_ON_FALSE(pongs && left && back && pongs2 && gone && back2 && pongs3, ESP_FAIL, "scen",
                        "scenario a incomplete");
    return ESP_OK;
}

// Scenario b: roles swapped. The peer is the fixed root and this board joins as its child; then
// the parent goes away, gracefully for 25 s (long enough for no-parent-found and parent reselection
// scans on channel 1) and then abruptly (peer reset), and this board rejoins each time.
static esp_err_t scen_send_root(const char *text)
{
    mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN,
                        .tos = MESH_TOS_P2P};
    return esp_mesh_send(NULL, &data, MESH_DATA_P2P, NULL, 0);
}

static unsigned scen_root_pings(unsigned base, unsigned count)
{
    unsigned pongs = 0;
    for (unsigned n = base; n < base + count && scen_parent; n++) {
        char text[24];
        snprintf(text, sizeof text, "c3m ping %u", n);
        if (scen_send_root(text) == ESP_OK) {
            snprintf(text, sizeof text, "c3m pong %u", n);
            pongs += scen_expect(text, 30);
        }
    }
    return pongs;
}

static void scen_child_queries(const char *when)
{
    mesh_addr_t parent = {0};
    esp_err_t err = esp_mesh_get_parent_bssid(&parent);
    printf("CANDINFO mesh %s parent err=0x%x layer=%d root=%d active=%d total=%d\n", when, (unsigned)err,
           esp_mesh_get_layer(), esp_mesh_is_root(), esp_mesh_is_device_active(), esp_mesh_get_total_node_num());
}

static esp_err_t mesh_scenario_b(void)
{
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-b parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(1000));
    unsigned pongs = scen_root_pings(0, 3);
    printf("CAND scen-b data pongs=%d\n", pongs > 0);
    scen_child_queries("joined");
    printf("CAND scen-b root stop err=0x%x\n", (unsigned)scen_send_root("c3m leave soft 25"));
    bool lost = scen_wait(&scen_parent, false, 300);
    scen_child_queries("parent lost");
    bool back = scen_wait(&scen_parent, true, 1200);
    vTaskDelay(pdMS_TO_TICKS(1000));
    unsigned pongs2 = scen_root_pings(10, 3);
    printf("CAND scen-b soft lost=%d rejoined=%d pongs=%d\n", lost, back, pongs2 > 0);
    printf("CAND scen-b root reset err=0x%x\n", (unsigned)scen_send_root("c3m leave hard"));
    bool lost2 = scen_wait(&scen_parent, false, 600);
    scen_child_queries("parent reset");
    bool back2 = scen_wait(&scen_parent, true, 1200);
    vTaskDelay(pdMS_TO_TICKS(1000));
    unsigned pongs3 = scen_root_pings(20, 3);
    printf("CAND scen-b hard lost=%d rejoined=%d pongs=%d\n", lost2, back2, pongs3 > 0);
    scen_child_queries("end");
    printf("CANDINFO scen-b parent joins=%u losses=%u no_parent=%u\n", scen_parent_joins, scen_parent_losses,
           scen_no_parent);
    ESP_RETURN_ON_FALSE(pongs && lost && back && pongs2 && lost2 && back2 && pongs3, ESP_FAIL, "scen",
                        "scenario b incomplete");
    return ESP_OK;
}

#if defined(C3_MESH_SCENARIO_QS4A) || defined(C3_MESH_SCENARIO_QS4B) || defined(C3_MESH_SCENARIO_QS4C) || defined(C3_MESH_SCENARIO_QS4D)
// Scenarios qs4a and qs4b (n80 QUEUE-2 S4, coordinator rulings 2026-12-22): two of our own C3 boards with the rig's own
// hostapd AP as the mesh router on channel 1 (per-round random router SSID C3_MESH_SCEN_ROUTER and passphrase
// C3_MESH_SCEN_PSK, also the mesh-AP password). No A-MSDU sender; normal-priority senders only.
//   qs4a: the peer is the fixed root, connected to the router, with a 1000 TU beacon interval set before
//         esp_mesh_start (wifi-peer C3_PEER_MESH_ROOT, C3_PEER_MESH_BI1000); this board is its child.
//     A1. joined, 60 s in RUN; then one passive scan of channel 1;
//     A2. "c3m duty30": the root calls esp_mesh_ps_duty_signaling(1) once a second for 30 s;
//     A3. five times: "c3m deauth" (the root deauthenticates this child by AID), and in the same loop 30
//         non-blocking esp_mesh_send packets to the root; then wait for the rejoin.
//   qs4b: the peer is self-organised (C3_PEER_MESH_SELF) and becomes root first; this board starts later as a
//         designated root (esp_mesh_fix_root(true), MESH_ROOT); 90 s of root conflict handling, events logged.
//   qs4c/qs4d (QUEUE-2 S4 B redo, 2026-12-23): as qs4b, but both nodes disallow root conflicts
//         (esp_mesh_allow_root_conflicts(false) before esp_mesh_start; the default allows them, and every libmesh
//         roots-conflict path is gated on "not allowed"). This board is the designated root, started after the
//         peer's elected root (as qs4b), 150 s. qs4d adds a passive scan of channel 1 every 30 s: a root parses
//         other mesh beacons (esp_mesh_parse_beacon reads the conflict-roots elements) during scans (hypothesis).
static void scen_events(const char *when);
static esp_err_t mesh_scenario_qs4(void)
{
#ifdef C3_MESH_SCENARIO_QS4A
    bool joined = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-qs4 parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    /* A1. The parent's 1000 TU beacons while in RUN; then a passive scan of channel 1. */
    vTaskDelay(pdMS_TO_TICKS(60000));
    scen_child_queries("a1");
    wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 300};
    printf("CANDINFO scen-qs4 a1 passive scan ch1 err=0x%x\n", (unsigned)esp_wifi_scan_start(&scan, true));
    esp_wifi_clear_ap_list();
    /* A2. The root's duty signaling once a second for 30 s. */
    printf("CANDINFO scen-qs4 a2 ask duty30 err=0x%x\n", (unsigned)scen_send_root("c3m duty30"));
    vTaskDelay(pdMS_TO_TICKS(35000));
    scen_child_queries("a2");
    /* A3. Non-blocking sends queued while the root deauthenticates this child. */
    static const char text[] = "c3m qs4 data";
    for (unsigned round = 0; round < 5; round++) {
        if (!scen_wait(&scen_parent, true, 900)) {
            printf("CANDINFO scen-qs4 a3 round %u no parent\n", round);
            continue;
        }
        vTaskDelay(pdMS_TO_TICKS(3000));
        /* 15 queued, then the cue (also non-blocking, default TOS: P2P TOS would block), then 15 more. */
        unsigned ok = 0, refused = 0;
        esp_err_t first_refusal = ESP_OK, cue = ESP_OK;
        for (unsigned i = 0; i < 31; i++) {
            esp_err_t err;
            if (i == 15) {
                static const char cue_text[] = "c3m deauth";
                mesh_data_t c = {.data = (uint8_t *)cue_text, .size = sizeof cue_text, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_DEF};
                cue = esp_mesh_send(NULL, &c, MESH_DATA_P2P | MESH_DATA_NONBLOCK, NULL, 0);
                continue;
            }
            mesh_data_t data = {.data = (uint8_t *)text, .size = sizeof text, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_DEF};
            err = esp_mesh_send(NULL, &data, MESH_DATA_P2P | MESH_DATA_NONBLOCK, NULL, 0);
            if (err == ESP_OK) {
                ok++;
            } else {
                refused++;
                if (first_refusal == ESP_OK)
                    first_refusal = err;
            }
        }
        bool lost = scen_wait(&scen_parent, false, 100);
        printf("CANDINFO scen-qs4 a3 round %u cue=0x%x queued=%u refused=%u first_refusal=0x%x lost=%d\n", round,
               (unsigned)cue, ok, refused, (unsigned)first_refusal, lost);
    }
    bool back = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-qs4 a3 rejoined=%d\n", back);
    printf("CANDINFO scen-qs4 parent joins=%u losses=%u\n", scen_parent_joins, scen_parent_losses);
#else
    /* B. This board is a designated root next to the peer's elected root on the same mesh ID (qs4b, qs4c), or an
       elected root that the peer's designated root joins later (qs4d). */
#if defined(C3_MESH_SCENARIO_QS4C) || defined(C3_MESH_SCENARIO_QS4D)
    const unsigned scen_b_s = 150;
#else
    const unsigned scen_b_s = 90;
#endif
    printf("CANDINFO scen-qs4b conflicts_allowed=%d\n", esp_mesh_is_root_conflicts_allowed());
    for (unsigned t = 0; t < scen_b_s; t += 30) {
        vTaskDelay(pdMS_TO_TICKS(30000));
#ifdef C3_MESH_SCENARIO_QS4D
        wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 300};
        esp_err_t serr = esp_wifi_scan_start(&scan, true);
        uint16_t found = 0;
        esp_wifi_scan_get_ap_num(&found);
        esp_wifi_clear_ap_list();
        printf("CANDINFO scen-qs4d t=%u passive scan ch1 err=0x%x aps=%u\n", t, (unsigned)serr, found);
#endif
        scen_events("qs4b");
        printf("CANDINFO scen-qs4b root=%d layer=%d total=%d\n", esp_mesh_is_root(), esp_mesh_get_layer(),
               esp_mesh_get_total_node_num());
    }
    printf("CANDINFO scen-qs4b asked_yield=%u root_fixed=%u\n", scen_event_count[MESH_EVENT_ROOT_ASKED_YIELD],
           scen_event_count[MESH_EVENT_ROOT_FIXED]);
#endif
    puts("CAND scen-qs4 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QS4E
// Scenario qs4e (n80 QUEUE-2 S4 A3 redo, 2026-12-23): this board is the child of the peer's fixed root (wifi-peer
// C3_PEER_MESH_ROOT) on the rig's hostapd router, channel 1. A normal-priority sender task (priority 5) keeps blocking
// P2P-TOS esp_mesh_send calls to the root going, with esp_mesh_send_block_time(300) so a send never blocks for longer
// than 300 ms; after 3 s the main task sends the "c3m deauth" cue and the root deauthenticates this child by AID.
// Packets the mesh TX task dequeues after the station has left RUN go through esp_wifi_mesh_tx with the vap not in RUN
// (0x3006), the get_wifi_internal_state arm. Five rounds, each waiting for the rejoin. Counts only; no A-MSDU sender,
// no task above normal priority.
static volatile bool scen_qs4e_run;
static volatile unsigned scen_qs4e_ok, scen_qs4e_err, scen_qs4e_last_err;
static void scen_qs4e_sender(void *arg)
{
    (void)arg;
    static uint8_t payload[600];
    memset(payload, 0x5a, sizeof payload);
    while (scen_qs4e_run) {
        mesh_data_t data = {.data = payload, .size = sizeof payload, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_P2P};
        esp_err_t err = esp_mesh_send(NULL, &data, MESH_DATA_P2P, NULL, 0);
        if (err == ESP_OK) {
            scen_qs4e_ok++;
        } else {
            scen_qs4e_err++;
            scen_qs4e_last_err = err;
            vTaskDelay(pdMS_TO_TICKS(10));
        }
    }
    vTaskDelete(NULL);
}

static esp_err_t mesh_scenario_qs4e(void)
{
    printf("CANDINFO scen-qs4e send block time err=0x%x\n", (unsigned)esp_mesh_send_block_time(300));
    for (unsigned round = 0; round < 5; round++) {
        if (!scen_wait(&scen_parent, true, 1200)) {
            printf("CANDINFO scen-qs4e round %u no parent\n", round);
            continue;
        }
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_qs4e_ok = scen_qs4e_err = scen_qs4e_last_err = 0;
        scen_qs4e_run = true;
        if (xTaskCreate(scen_qs4e_sender, "qs4e", 4096, NULL, 5, NULL) != pdPASS) {
            scen_qs4e_run = false;
            return ESP_ERR_NO_MEM;
        }
        vTaskDelay(pdMS_TO_TICKS(3000));
        esp_err_t cue = scen_send_root("c3m deauth");
        bool lost = scen_wait(&scen_parent, false, 100);
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_qs4e_run = false;
        vTaskDelay(pdMS_TO_TICKS(1000));
        printf("CANDINFO scen-qs4e round %u cue=0x%x lost=%d sent=%u refused=%u last_err=0x%x\n", round, (unsigned)cue, lost,
               scen_qs4e_ok, scen_qs4e_err, scen_qs4e_last_err);
    }
    bool back = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-qs4e rejoined=%d joins=%u losses=%u\n", back, scen_parent_joins, scen_parent_losses);
    puts("CAND scen-qs4 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QS5
#include "esp_mesh_internal.h"
// Scenario qs5 (n80 QUEUE-2 S5 redesign, coordinator-approved 2026-12-22): three of our own C3 boards and the rig's
// hostapd router on channel 1. Peer R is the fixed root with two child slots from boot; peer P is R's child; this board
// is configured as a node and, before esp_mesh_start, names P's mesh AP as its parent with esp_mesh_set_parent (MESH_NODE,
// layer 3; "can be called at any time after mesh is configured"). P's mesh AP BSSID is C3_PEER_STA_MAC; its SSID is
// taken from a passive scan of channel 1 by that BSSID (fallback: the stack's ESPM_ form). Joined, this board logs its
// station config, turns self-organised parent selection back on keeping the parent (esp_mesh_set_self_organized(true,
// false)) and sets a high parent-RSSI threshold (esp_mesh_set_switch_parent_paras) so P counts as weak; then waits for a
// parent switch to R (free slot, layer 2). Counts only; TX as every mesh scenario.
static void scen_events(const char *when);
static const uint8_t scen_qs5_p_ap[6] = {C3_SCEN_QR_PEER_BYTES};
static void scen_qs5_set_parent(void)
{
    /* 2026-12-23 (S5 redo, as ESP-IDF's examples/mesh/manual_networking): called after esp_mesh_start with
       self-organised networking off; a passive scan that shows hidden APs, then esp_mesh_scan_get_ap_record gives
       peer P's mesh-AP record (its SSID, hidden in the beacon) and its mesh association element (layer, mesh ID).
       apiqs5 (password set, layer == max layer) got 0x4008; apiqs5b (SSID formed by hand) got reason 201. */
    wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 400, .show_hidden = true};
    esp_err_t serr = esp_wifi_scan_start(&scan, true);
    uint16_t n = 0;
    esp_wifi_scan_get_ap_num(&n);
    wifi_config_t parent = {0};
    mesh_assoc_t passoc = {0};
    bool found = false;
    for (uint16_t i = 0; i < n; i++) {
        wifi_ap_record_t rec = {0};
        mesh_assoc_t assoc = {0};
        int ie_len = 0;
        esp_mesh_scan_get_ap_ie_len(&ie_len);
        if (esp_mesh_scan_get_ap_record(&rec, &assoc) != ESP_OK)
            break;
        if (!found && ie_len == sizeof assoc && memcmp(rec.bssid, scen_qs5_p_ap, 6) == 0) {
            memcpy(parent.sta.ssid, rec.ssid, sizeof parent.sta.ssid);
            parent.sta.channel = rec.primary;
            passoc = assoc;
            found = true;
        }
    }
    esp_wifi_clear_ap_list();
    memcpy(parent.sta.bssid, scen_qs5_p_ap, 6);
    parent.sta.bssid_set = 1;
    printf("CANDINFO scen-qs5 parent scan err=0x%x aps=%u p_found=%d p_layer=%d\n", (unsigned)serr, n, found, found ? passoc.layer : -1);
    esp_err_t err = found ? esp_mesh_set_parent(&parent, (mesh_addr_t *)&passoc.mesh_id, MESH_NODE, passoc.layer + 1) : ESP_FAIL;
    printf("CAND scen-qs5 set_parent err=0x%x\n", (unsigned)err);
}

#ifdef C3_QS5_TXSTEER
// QUEUE-2 S5 TX steering (coordinator ruling 2026-12-23, at most 3 rounds): peer R (fixed root) starts at 2 dBm and
// peer P (R's child) at the 10 dBm cap; this board stays self-organised. Before esp_mesh_start a passive scan reads the
// RSSI of P's mesh AP and of the other hidden mesh AP (R's); the parent selection threshold is set between them so
// the board picks P. 150 s after their start R steps up to the cap and P down to 2 dBm (wifi-peer TXSTEP_UP/DOWN);
// cnx_rssi at the same midpoint makes P a weak parent (WEAK_PARENT -> parent_select -> set_parent_candidate).
static int scen_qs5_mid = -60, scen_qs5_rssi_r;
static void scen_qs5_steer_paras(void)
{
    wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 400, .show_hidden = true};
    int rssi_p = 0, rssi_r = 0;
    for (int attempt = 0; attempt < 3 && !(rssi_p && rssi_r); attempt++) {
        esp_err_t serr = esp_wifi_scan_start(&scan, true);
        uint16_t n = 0;
        esp_wifi_scan_get_ap_num(&n);
        wifi_ap_record_t *recs = n ? calloc(n, sizeof *recs) : NULL;
        uint16_t got = n;
        if (recs && esp_wifi_scan_get_ap_records(&got, recs) == ESP_OK) {
            for (uint16_t i = 0; i < got; i++) {
                if (memcmp(recs[i].bssid, scen_qs5_p_ap, 6) == 0)
                    rssi_p = recs[i].rssi;
#ifdef C3_SCEN_QS5_R_BYTES
                else if (memcmp(recs[i].bssid, (const uint8_t[6]){C3_SCEN_QS5_R_BYTES}, 6) == 0)
                    rssi_r = recs[i].rssi;  /* R's mesh AP, by its MAC */
#else
                else if (!recs[i].ssid[0])
                    rssi_r = recs[i].rssi;  /* round 1: the first other hidden AP (not necessarily R's) */
#endif
            }
        }
        free(recs);
        esp_wifi_clear_ap_list();
        printf("CANDINFO scen-qs5t scan %d err=0x%x aps=%u rssi_p=%d rssi_r=%d\n", attempt, (unsigned)serr, n, rssi_p, rssi_r);
    }
    if (rssi_p && rssi_r)
        scen_qs5_mid = (rssi_p + rssi_r) / 2;
    scen_qs5_rssi_r = rssi_r;
    mesh_switch_parent_t paras = {0};
    esp_err_t perr = esp_mesh_get_switch_parent_paras(&paras);
    paras.duration_ms = 5000;
    paras.select_rssi = scen_qs5_mid;
    paras.switch_rssi = scen_qs5_mid - 5;
    paras.cnx_rssi = scen_qs5_mid;
    printf("CAND scen-qs5t paras mid=%d get=0x%x set=0x%x\n", scen_qs5_mid, (unsigned)perr,
           (unsigned)esp_mesh_set_switch_parent_paras(&paras));
}
#endif

static esp_err_t mesh_scenario_qs5(void)
{
#ifdef C3_QS5_TXSTEER
    {
    bool joined = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-qs5 parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(3000));
    mesh_addr_t first = {0};
    esp_mesh_get_parent_bssid(&first);
    wifi_ap_record_t ap = {0};
    esp_wifi_sta_get_ap_info(&ap);
    printf("CANDINFO scen-qs5t joined layer=%d parent_is_p=%d rssi=%d\n", esp_mesh_get_layer(),
           memcmp(first.addr, scen_qs5_p_ap, 6) == 0, ap.rssi);
    wifi_config_t sta = {0};
    esp_wifi_get_config(WIFI_IF_STA, &sta);
    printf("CANDINFO scen-qs5 sta config bssid_set=%d channel=%u\n", sta.sta.bssid_set, sta.sta.channel);
    /* Round 2 on (2026-12-23): once under P, P counts as weak 4 dB below its current RSSI (P steps down 8 dB), and
       any candidate stronger than R's scanned RSSI + 2 dB qualifies (R steps up 8 dB). Round 3: the thresholds are
       set only after P's RSSI has dropped (round 2's early weak scan found R still at 2 dBm, failed, and re-armed the
       parent monitor at a 385 s interval), so the first weak check sees the stepped powers. */
    int rssi0 = ap.rssi;
    for (unsigned i = 0; i < 300 && rssi0; i++) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        wifi_ap_record_t now_ap = {0};
        if (esp_wifi_sta_get_ap_info(&now_ap) == ESP_OK && now_ap.rssi <= rssi0 - 5) {
            printf("CANDINFO scen-qs5t parent rssi dropped %d -> %d after %u s\n", rssi0, now_ap.rssi, i + 1);
            vTaskDelay(pdMS_TO_TICKS(5000));  /* R's step comes about 15 s before P's: both are in by now */
            break;
        }
    }
    if (memcmp(first.addr, scen_qs5_p_ap, 6) == 0 && rssi0 && scen_qs5_rssi_r) {
        ap.rssi = rssi0;
        mesh_switch_parent_t paras = {0};
        esp_err_t perr = esp_mesh_get_switch_parent_paras(&paras);
        paras.duration_ms = 5000;
        paras.cnx_rssi = ap.rssi - 4;
        paras.select_rssi = scen_qs5_rssi_r + 2;
        paras.switch_rssi = scen_qs5_rssi_r - 3;
        printf("CAND scen-qs5t paras2 cnx=%d select=%d get=0x%x set=0x%x\n", paras.cnx_rssi, paras.select_rssi,
               (unsigned)perr, (unsigned)esp_mesh_set_switch_parent_paras(&paras));
    }
    unsigned joins = scen_parent_joins;
    bool switched = false;
    for (unsigned i = 0; i < 2400 && !switched; i++) {  /* up to 240 s: the peers step at 150 s */
        vTaskDelay(pdMS_TO_TICKS(100));
        if (i % 300 == 0) {
            esp_wifi_sta_get_ap_info(&ap);
            printf("CANDINFO scen-qs5t t=%u layer=%d rssi=%d\n", i / 10, esp_mesh_get_layer(), ap.rssi);
        }
        mesh_addr_t now = {0};
        esp_mesh_get_parent_bssid(&now);
        switched = scen_parent_joins > joins && scen_parent && memcmp(now.addr, first.addr, 6) != 0;
    }
    scen_events("qs5");
    printf("CANDINFO scen-qs5 switched=%d layer=%d joins=%u losses=%u\n", switched, esp_mesh_get_layer(),
           scen_parent_joins, scen_parent_losses);
    puts("CAND scen-qs5 sweep done");
    return ESP_OK;
    }
#endif
    vTaskDelay(pdMS_TO_TICKS(2000));
    scen_qs5_set_parent();
    bool joined = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-qs5 parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(5000));
    mesh_addr_t bssid = {0};
    esp_mesh_get_parent_bssid(&bssid);
    printf("CANDINFO scen-qs5 joined layer=%d parent_is_p=%d\n", esp_mesh_get_layer(), memcmp(bssid.addr, scen_qs5_p_ap, 6) == 0);
    wifi_config_t sta = {0};
    esp_err_t gerr = esp_wifi_get_config(WIFI_IF_STA, &sta);
    printf("CANDINFO scen-qs5 sta config err=0x%x bssid_set=%d bssid_is_p=%d channel=%u\n", (unsigned)gerr, sta.sta.bssid_set,
           memcmp(sta.sta.bssid, scen_qs5_p_ap, 6) == 0, sta.sta.channel);
    printf("CAND scen-qs5 self_organized err=0x%x\n", (unsigned)esp_mesh_set_self_organized(true, false));
    mesh_switch_parent_t paras = {0};
    esp_err_t perr = esp_mesh_get_switch_parent_paras(&paras);
    paras.duration_ms = 5000;
    paras.cnx_rssi = -10;
    paras.select_rssi = -90;  /* S5 redo: any of our boards on the bench qualifies as the new parent */
    paras.switch_rssi = -95;
    printf("CAND scen-qs5 switch paras get=0x%x set=0x%x\n", (unsigned)perr, (unsigned)esp_mesh_set_switch_parent_paras(&paras));
    unsigned joins = scen_parent_joins;
    bool switched = false;
    for (unsigned i = 0; i < 1200 && !switched; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        switched = scen_parent_joins > joins && scen_parent && esp_mesh_get_layer() == 2;
    }
    scen_events("qs5");
    printf("CANDINFO scen-qs5 switched_to_layer2=%d layer=%d joins=%u losses=%u\n", switched, esp_mesh_get_layer(),
           scen_parent_joins, scen_parent_losses);
    puts("CAND scen-qs5 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QS6
// Scenario qs6 (the cnx_update_bss_more 0x54 witness proposed in sweep2/README.md; in domain per review 78; requested by
// the coordinator 2026-12-22): one board, the fixed mesh root, connected to the rig's own hostapd router on channel 1.
// Joined, it turns self-organised networking off (esp_mesh_set_self_organized(0, 0)), switches Wi-Fi to AP-only mode
// (esp_wifi_set_mode(WIFI_MODE_AP), which destroys the STA vap while the mesh quick table stays set) and runs passive
// scans of channel 1 while our AP beacons. If a beacon then reaches cnx_update_bss_more, its g_ic+16 test takes the
// NULL arm; the function dereferences the STA vap again right after, so retail would fault there (the observable).
// TX capped and read back after the mode change. Counts only.
static esp_err_t mesh_scenario_qs6(void)
{
    bool joined = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-qs6 router joined=%d root=%d\n", joined, esp_mesh_is_root());
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no router");
    vTaskDelay(pdMS_TO_TICKS(5000));
    printf("CAND scen-qs6 self_organized off err=0x%x\n", (unsigned)esp_mesh_set_self_organized(false, false));
    printf("CAND scen-qs6 set_mode ap err=0x%x\n", (unsigned)esp_wifi_set_mode(WIFI_MODE_AP));
    printf("CANDINFO scen-qs6 tx power err=0x%x\n", (unsigned)esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4));
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-qs6 tx power readback_qdbm=%d ok=%d\n", power, power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 400};
    unsigned ok = 0;
    for (unsigned n = 0; n < 5; n++) {
        esp_err_t err = esp_wifi_scan_start(&scan, true);
        ok += err == ESP_OK;
        printf("CANDINFO scen-qs6 ap-mode scan %u err=0x%x\n", n, (unsigned)err);
        esp_wifi_clear_ap_list();
    }
    vTaskDelay(pdMS_TO_TICKS(5000));
    printf("CAND scen-qs6 survived scans_ok=%u\n", ok);
    return ESP_OK;
}
#endif

// Scenario c: mesh power save. Both nodes enable PS before start; this board (fixed root) sets its
// device duty and the network duty (the root is the NWK-DUTY-MASTER), the peer child joins with a
// requested device duty; data both ways under PS, then the network duty changes (duty signaling to
// the child), the device duty type changes to demand, and the duties are queried throughout.
static void scen_duties(const char *when)
{
    int dev = -1, dev_type = -1, nwk = -1, mins = -2, nwk_type = -1, rule = -1;
    esp_err_t e1 = esp_mesh_get_active_duty_cycle(&dev, &dev_type);
    esp_err_t e2 = esp_mesh_get_network_duty_cycle(&nwk, &mins, &nwk_type, &rule);
    printf("CAND scen-c %s duties err=0x%x/0x%x dev=%d type=%d nwk=%d mins=%d master=%d rule=%d ps=%d\n", when,
           (unsigned)e1, (unsigned)e2, dev, dev_type, nwk, mins, (nwk_type & MESH_PS_NETWORK_DUTY_MASTER) != 0, rule,
           esp_mesh_is_ps_enabled());
    printf("CANDINFO scen-c %s running=%d active=%d\n", when, esp_mesh_get_running_active_duty_cycle(),
           esp_mesh_is_device_active());
}

static esp_err_t mesh_scenario_c(void)
{
    SCEN_CHECK(esp_mesh_set_active_duty_cycle(50, MESH_PS_DEVICE_DUTY_REQUEST), "scen-c device duty");
    SCEN_CHECK(esp_mesh_set_network_duty_cycle(25, -1, MESH_PS_NETWORK_DUTY_APPLIED_ENTIRE), "scen-c network duty");
    scen_duties("start");
    bool joined = scen_wait(&scen_child, true, 1200);
    printf("CAND scen-c child joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no child");
    vTaskDelay(pdMS_TO_TICKS(3000));
    unsigned pongs = scen_pings(0, 4);
    printf("CAND scen-c data pongs=%d\n", pongs > 0);
    scen_queries("ps joined");
    scen_duties("joined");
    // A new network duty: the root signals it to the child (duty signaling).
    SCEN_CHECK(esp_mesh_set_network_duty_cycle(40, -1, MESH_PS_NETWORK_DUTY_APPLIED_ENTIRE), "scen-c network duty 2");
    SCEN_CHECK(esp_mesh_ps_duty_signaling(3), "scen-c duty signaling");
    vTaskDelay(pdMS_TO_TICKS(10000));
    unsigned pongs2 = scen_pings(10, 4);
    printf("CAND scen-c data2 pongs=%d\n", pongs2 > 0);
    scen_duties("signalled");
    // The device demands its own duty.
    SCEN_CHECK(esp_mesh_set_active_duty_cycle(30, MESH_PS_DEVICE_DUTY_DEMAND), "scen-c device demand");
    vTaskDelay(pdMS_TO_TICKS(10000));
    unsigned pongs3 = scen_pings(20, 4);
    printf("CAND scen-c data3 pongs=%d\n", pongs3 > 0);
    scen_duties("demand");
    printf("CANDINFO scen-c joins=%u leaves=%u\n", scen_child_joins, scen_child_leaves);
    ESP_RETURN_ON_FALSE(pongs && pongs2 && pongs3, ESP_FAIL, "scen", "scenario c incomplete");
    return ESP_OK;
}

// Scenario d: data paths and routing, this board the fixed root, the peer a child. Group IDs (the
// child joins a group, the root sends to it, then deletes it), broadcast, the child's to-DS packet
// read with esp_mesh_recv_toDS on the root (to a documentation address, 192.0.2.1; there is no router,
// so nothing leaves the mesh), to-DS state, and subnet and routing queries.
static const mesh_addr_t scen_group = {.addr = {0x01, 0x00, 0x5e, 0xc3, 0x00, 0x01}};

static unsigned scen_send_expect(const mesh_addr_t *to, int flag, const char *text, const char *want)
{
    mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN,
                        .tos = MESH_TOS_P2P};
    esp_err_t err = esp_mesh_send(to, &data, flag, NULL, 0);
    printf("CAND scen-d send %s err=0x%x\n", text, (unsigned)err);
    return err == ESP_OK && scen_expect(want, 50);
}

static esp_err_t mesh_scenario_d(void)
{
    bool joined = scen_wait(&scen_child, true, 900);
    printf("CAND scen-d child joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no child");
    // Wait for the child's "c3m up" first, as scenario a does: in the coverage image the first
    // received frames also pay each new body's first-entry bookkeeping (interrupts masked).
    printf("CANDINFO scen-d up=%d\n", scen_expect("c3m up", 100));
    unsigned pongs = scen_pings(0, 2);
    // Groups: this node joins too, the child is asked to join, then a group send.
    SCEN_CHECK(esp_mesh_set_group_id(&scen_group, 1), "scen-d set group");
    printf("CAND scen-d group num=%d mine=%d\n", esp_mesh_get_group_num(), esp_mesh_is_my_group(&scen_group));
    mesh_addr_t list[2] = {0};
    printf("CAND scen-d group list err=0x%x\n", (unsigned)esp_mesh_get_group_list(list, 1));
    mesh_addr_t child;
    memcpy(child.addr, scen_child_mac, 6);
    unsigned grp_ok = scen_send_expect(&child, MESH_DATA_P2P, "c3m group join", "c3m group ok");
    unsigned gpong = scen_send_expect(&scen_group, MESH_DATA_GROUP, "c3m ping 40", "c3m pong 40");
    // Broadcast.
    const mesh_addr_t bcast = {.addr = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff}};
    unsigned bpong = scen_send_expect(&bcast, MESH_DATA_P2P, "c3m ping 41", "c3m pong 41");
    // To-DS: the child sends toward an external address; the root reads it and drops it.
    SCEN_CHECK(esp_mesh_post_toDS_state(true), "scen-d tods state on");
    unsigned tods_ok = scen_send_expect(&child, MESH_DATA_P2P, "c3m tods", "c3m tods sent");
    mesh_addr_t from = {0}, to = {0};
    static uint8_t buffer[64];
    mesh_data_t data = {.data = buffer, .size = sizeof buffer};
    int flag = 0;
    esp_err_t err = esp_mesh_recv_toDS(&from, &to, &data, 5000, &flag, NULL, 0);
    printf("CAND scen-d recv tods err=0x%x tods=%d port=%u\n", (unsigned)err, (flag & MESH_DATA_TODS) != 0,
           err == ESP_OK ? (unsigned)to.mip.port : 0);
    SCEN_CHECK(esp_mesh_post_toDS_state(false), "scen-d tods state off");
    // Subnet and routing queries, then leave the group.
    mesh_addr_t nodes[4];
    int num = 0;
    esp_mesh_get_subnet_nodes_num(&child, &num);
    printf("CAND scen-d subnet num=%d list err=0x%x\n", num,
           (unsigned)esp_mesh_get_subnet_nodes_list(&child, nodes, num > 0 ? num : 1));
    scen_queries("routes");
    SCEN_CHECK(esp_mesh_delete_group_id(&scen_group, 1), "scen-d delete group");
    printf("CAND scen-d group num after=%d\n", esp_mesh_get_group_num());
    printf("CAND scen-d data pongs=%d group=%u gpong=%u bpong=%u tods=%u\n", pongs > 0, grp_ok, gpong, bpong, tods_ok);
    ESP_RETURN_ON_FALSE(pongs && grp_ok && gpong && bpong && tods_ok && err == ESP_OK, ESP_FAIL, "scen",
                        "scenario d incomplete");
    return ESP_OK;
}

// Scenario e: two fixed roots with the same mesh ID (both boards ours, channel 1). Each sees the
// other's root beacons: root-conflict handling. This board also toggles root-conflict permission and
// asks to waive its root role (a vote), then queries its root state.
static void scen_events(const char *when)
{
    printf("CANDINFO scen-e %s events", when);
    for (int i = 0; i < 48; i++) {
        if (scen_event_count[i]) {
            printf(" %d:%u", i, scen_event_count[i]);
        }
    }
    printf("\n");
}

static esp_err_t mesh_scenario_e(void)
{
    vTaskDelay(pdMS_TO_TICKS(30000));  // both roots up and beaconing
    scen_events("both roots");
    printf("CAND scen-e state root=%d fixed=%d conflicts_allowed=%d\n", esp_mesh_is_root(), esp_mesh_is_root_fixed(),
           esp_mesh_is_root_conflicts_allowed());
    printf("CAND scen-e allow conflicts off err=0x%x\n", (unsigned)esp_mesh_allow_root_conflicts(false));
    vTaskDelay(pdMS_TO_TICKS(15000));
    scen_events("conflicts off");
    printf("CAND scen-e allow conflicts on err=0x%x\n", (unsigned)esp_mesh_allow_root_conflicts(true));
    mesh_vote_t vote = {.percentage = 0.9f, .is_rc_specified = false, .config = {.attempts = 15}};
    printf("CAND scen-e waive root err=0x%x\n", (unsigned)esp_mesh_waive_root(&vote, MESH_VOTE_REASON_ROOT_INITIATED));
    vTaskDelay(pdMS_TO_TICKS(20000));
    scen_events("after waive");
    printf("CANDINFO scen-e end root=%d layer=%d total=%d vote_pct=%d\n", esp_mesh_is_root(), esp_mesh_get_layer(),
           esp_mesh_get_total_node_num(), (int)(esp_mesh_get_vote_percentage() * 100));
    return ESP_OK;
}

// Scenario f: no parent found. As b (the peer is the fixed root, this board its child), but the root
// stops its mesh for 240 s: with the default attempts (esp_mesh_init: fail = 60) the child's
// look-for-network counter reaches attemps.fail and the stack posts MESH_EVENT_NO_PARENT_FOUND. The
// time from parent loss to that event and the event's scan_times give the attempt period on this board.
static esp_err_t mesh_scenario_f(void)
{
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-f parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(1000));
    unsigned pongs = scen_root_pings(0, 3);
    printf("CAND scen-f root stop err=0x%x\n", (unsigned)scen_send_root("c3m leave soft 240"));
    bool lost = scen_wait(&scen_parent, false, 300);
    for (unsigned i = 0; i < 2600 && !scen_no_parent; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CAND scen-f lost=%d no_parent_found=%d\n", lost, scen_no_parent > 0);
    printf("CANDINFO scen-f no-parent-found after_ms=%lld scan_times=%d\n",
           scen_no_parent ? (long long)((scen_no_parent_us - scen_lost_us) / 1000) : -1LL, scen_no_parent_scans);
    bool back = scen_wait(&scen_parent, true, 3000);
    vTaskDelay(pdMS_TO_TICKS(1000));
    unsigned pongs2 = scen_root_pings(10, 3);
    printf("CAND scen-f rejoined=%d pongs=%d/%d\n", back, pongs > 0, pongs2 > 0);
    printf("CANDINFO scen-f parent joins=%u losses=%u no_parent=%u\n", scen_parent_joins, scen_parent_losses,
           scen_no_parent);
    ESP_RETURN_ON_FALSE(pongs && lost && scen_no_parent && back && pongs2, ESP_FAIL, "scen", "scenario f incomplete");
    return ESP_OK;
}

#ifdef C3_MESH_SCENARIO_G
// Scenario g (coordinator-approved 2026-12-19): mesh power save on a NON-ROOT node. This board is the
// child of the peer's fixed root (as in b). It enables PS before start (the API allows it only then) but
// joins with PS stopped (device duty 100, set right after start; the peer root runs without PS), then
// sets a demand device duty of 10, exchanges data under PS with idle stretches between batches (so the
// PS sleep path runs on a non-root node), then stops PS again (duty 100).
/* Scenario g's sends never block: a send that starts as the parent drops must not stall the run (the first
 * C3-to-C3 attempt hung there, so the diagnostic never reached its coverage dump). esp_mesh_send blocks for
 * MESH_TOS_P2P even with MESH_DATA_NONBLOCK, so these use the default TOS. */
static unsigned scen_g_pings(unsigned base, unsigned count)
{
    unsigned pongs = 0;
    for (unsigned n = base; n < base + count && scen_parent; n++) {
        char text[24];
        snprintf(text, sizeof text, "c3m ping %u", n);
        mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN,
                            .tos = MESH_TOS_DEF};
        if (esp_mesh_send(NULL, &data, MESH_DATA_P2P | MESH_DATA_NONBLOCK, NULL, 0) == ESP_OK) {
            snprintf(text, sizeof text, "c3m pong %u", n);
            pongs += scen_expect(text, 30);
        }
    }
    return pongs;
}

static esp_err_t mesh_scenario_g(void)
{
    printf("CAND scen-g join duty 100 err=0x%x\n", (unsigned)esp_mesh_set_active_duty_cycle(100, MESH_PS_DEVICE_DUTY_DEMAND));
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-g parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(1000));
    printf("CAND scen-g duty demand err=0x%x\n", (unsigned)esp_mesh_set_active_duty_cycle(10, MESH_PS_DEVICE_DUTY_DEMAND));
    int dev = -1, dev_type = -1;
    esp_err_t e = esp_mesh_get_active_duty_cycle(&dev, &dev_type);
    printf("CAND scen-g duty err=0x%x dev=%d type=%d ps=%d\n", (unsigned)e, dev, dev_type, esp_mesh_is_ps_enabled());
    unsigned pongs = 0, batches = 0;
    for (unsigned batch = 0; batch < 4; batch++) {
        if (scen_parent) {
            batches++;
            pongs += scen_g_pings(batch * 10, 3);
        }
        scen_child_queries("ps");
        printf("CANDINFO scen-g ps running=%d active=%d parent=%d\n", esp_mesh_get_running_active_duty_cycle(),
               esp_mesh_is_device_active(), scen_parent);
        vTaskDelay(pdMS_TO_TICKS(12000));  /* idle under PS */
    }
    /* Under PS the link may drop (a weak parent); the counts depend on the radio, so they are CANDINFO and the
     * scenario passes once it joined: the targets are the non-root PS paths, not the data. */
    printf("CANDINFO scen-g ps batches=%u pongs=%u\n", batches, pongs);
    printf("CAND scen-g duty stop err=0x%x\n", (unsigned)esp_mesh_set_active_duty_cycle(100, MESH_PS_DEVICE_DUTY_DEMAND));
    vTaskDelay(pdMS_TO_TICKS(1000));
    printf("CANDINFO scen-g after-ps pongs=%u\n", scen_g_pings(50, 3));
    scen_child_queries("end");
    printf("CANDINFO scen-g parent joins=%u losses=%u no_parent=%u\n", scen_parent_joins, scen_parent_losses,
           scen_no_parent);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_H
// Scenario h (coordinator-approved 2026-12-20): a single-board public-API sweep for the libnet80211
// bodies that are public esp_wifi_* / esp_mesh_* / esp_phy calls themselves (evidence/c3-snowball-08/
// libnet80211/census.json). No association, no AP, no mesh start (so no mesh beacons): the only scan is
// passive on channel 1 (no probe requests) with TX capped at C3_MESH_SCEN_TX_DBM; scan results are
// counted only. Error returns are expected for several calls (state not set up): the body is entered
// either way, which is what reach needs, so they are CANDINFO and the sweep goes on.
#define H_CALL(call, what) printf("CANDINFO scen-h %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_h_csi;
static void scen_h_csi_cb(void *ctx, wifi_csi_info_t *info)
{
    (void)ctx;
    (void)info;
    scen_h_csi++;  /* counted only, never stored */
}

static esp_err_t api_sweep_h(void)
{
    SCEN_CHECK(esp_wifi_stop(), "scen-h stop");
    /* Locally administered unicast: bit 1 of byte 0 set, bit 0 clear; never another device's MAC. */
    uint8_t mac[6];
    esp_fill_random(mac, sizeof mac);
    mac[0] = (uint8_t)((mac[0] & 0xfc) | 0x02);
    H_CALL(esp_wifi_set_mac(WIFI_IF_STA, mac), "set_mac");
    H_CALL(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N), "set_protocol");
    wifi_protocols_t protocols = {.ghz_2g = WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N};
    H_CALL(esp_wifi_set_protocols(WIFI_IF_STA, &protocols), "set_protocols");
    H_CALL(esp_wifi_get_protocols(WIFI_IF_STA, &protocols), "get_protocols");
    H_CALL(esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW20), "set_bandwidth");
    wifi_bandwidths_t bws = {.ghz_2g = WIFI_BW20};
    H_CALL(esp_wifi_set_bandwidths(WIFI_IF_STA, &bws), "set_bandwidths");
    H_CALL(esp_wifi_get_bandwidths(WIFI_IF_STA, &bws), "get_bandwidths");
    H_CALL(esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY), "set_band_mode");
    H_CALL(esp_wifi_set_band(WIFI_BAND_2G), "set_band");
    wifi_band_t band = 0;
    H_CALL(esp_wifi_get_band(&band), "get_band");
    H_CALL(esp_wifi_config_11b_rate(WIFI_IF_STA, false), "config_11b_rate");
    H_CALL(esp_wifi_config_80211_tx_rate(WIFI_IF_STA, WIFI_PHY_RATE_1M_L), "config_80211_tx_rate");
    wifi_tx_rate_config_t rate = {.phymode = WIFI_PHY_MODE_11G, .rate = WIFI_PHY_RATE_1M_L};
    H_CALL(esp_wifi_config_80211_tx(WIFI_IF_STA, &rate), "config_80211_tx");
    H_CALL(esp_wifi_disable_pmf_config(WIFI_IF_STA), "disable_pmf_config");
    wifi_csi_config_t csi = {.lltf_en = true, .htltf_en = true, .stbc_htltf2_en = true, .ltf_merge_en = true,
                             .channel_filter_en = true};
    H_CALL(esp_wifi_set_csi_config(&csi), "set_csi_config");
    H_CALL(esp_wifi_set_csi_rx_cb(scen_h_csi_cb, NULL), "set_csi_rx_cb");
    H_CALL(esp_wifi_set_csi(true), "set_csi on");
    wifi_promiscuous_filter_t filter = {0};
    H_CALL(esp_wifi_get_promiscuous_filter(&filter), "get_promiscuous_filter");
    H_CALL(esp_wifi_get_promiscuous_ctrl_filter(&filter), "get_promiscuous_ctrl_filter");
    H_CALL(esp_wifi_connectionless_module_set_wake_interval(100), "connectionless_wake_interval");
    H_CALL(esp_wifi_clear_fast_connect(), "clear_fast_connect");
    H_CALL(esp_wifi_statis_dump(0), "statis_dump");

    SCEN_CHECK(esp_wifi_start(), "scen-h start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-h tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-h tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");

    /* One ordinary passive scan on channel 1 (no probe requests); results counted only. */
    wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120};
    H_CALL(esp_wifi_scan_start(&scan, true), "scan_start passive ch1");
    uint16_t found = 0;
    esp_wifi_scan_get_ap_num(&found);
    uint16_t room = found > 8 ? 8 : found;
    wifi_ap_record_t *records = calloc(room ? room : 1, sizeof *records);
    ESP_RETURN_ON_FALSE(records != NULL, ESP_ERR_NO_MEM, "scen", "records");
    H_CALL(esp_wifi_scan_get_ap_records(&room, records), "scan_get_ap_records");
    free(records);  /* nothing from the records is printed */
    printf("CANDINFO scen-h scan count=%u\n", (unsigned)found);

    uint8_t primary = 0;
    wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
    H_CALL(esp_wifi_get_home_channel(&primary, &second), "get_home_channel");
    H_CALL(esp_wifi_ftm_resp_set_offset(0), "ftm_resp_set_offset");
    H_CALL(esp_wifi_set_csi(false), "set_csi off");
    printf("CANDINFO scen-h csi callbacks=%u\n", scen_h_csi);

    /* Mesh: init and configure only, never start. */
    SCEN_CHECK(esp_mesh_init(), "scen-h mesh init");
    mesh_cfg_t cfg = MESH_INIT_CONFIG_DEFAULT();
    memcpy(cfg.mesh_id.addr, scen_mesh_id, 6);
    cfg.channel = 1;
    cfg.allow_channel_switch = false;
    cfg.router.ssid_len = sizeof C3_MESH_SCEN_ROUTER - 1;  // random, nonexistent
    memcpy(cfg.router.ssid, C3_MESH_SCEN_ROUTER, cfg.router.ssid_len);
    memcpy(cfg.mesh_ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    H_CALL(esp_mesh_set_ap_authmode(WIFI_AUTH_WPA2_PSK), "mesh set_ap_authmode");
    H_CALL(esp_mesh_set_config(&cfg), "mesh set_config");
    H_CALL(esp_mesh_allow_root_conflicts(false), "mesh allow_root_conflicts");
    int duty = -1, duty_type = -1, minutes = -1, rule = -1;
    H_CALL(esp_mesh_get_active_duty_cycle(&duty, &duty_type), "mesh get_active_duty_cycle");
    H_CALL(esp_mesh_set_active_duty_cycle(50, MESH_PS_DEVICE_DUTY_REQUEST), "mesh set_active_duty_cycle");
    H_CALL(esp_mesh_get_network_duty_cycle(&duty, &minutes, &duty_type, &rule), "mesh get_network_duty_cycle");
    H_CALL(esp_mesh_set_network_duty_cycle(50, -1, MESH_PS_NETWORK_DUTY_APPLIED_ENTIRE), "mesh set_network_duty_cycle");
    printf("CANDINFO scen-h mesh running_duty=%d assoc_expire=%d tsf=%lld\n",
           esp_mesh_get_running_active_duty_cycle(), esp_mesh_get_ap_assoc_expire(),
           (long long)esp_mesh_get_tsf_time());
    H_CALL(esp_mesh_ps_duty_signaling(1), "mesh ps_duty_signaling");
    int ie_len = 0;
    H_CALL(esp_mesh_scan_get_ap_ie_len(&ie_len), "mesh scan_get_ap_ie_len");
    wifi_ap_record_t record;
    uint8_t ie[64];
    H_CALL(esp_mesh_scan_get_ap_record(&record, ie), "mesh scan_get_ap_record");
    SCEN_CHECK(esp_mesh_deinit(), "scen-h mesh deinit");

    /* esp_wifi_coex_pwr_configure, esp_wifi_beacon_offset_sample_beacon and esp_phy_apply_phy_init_data
     * are declared only under non-default Kconfig (CONFIG_ESP_COEX_POWER_MANAGEMENT,
     * CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE, CONFIG_ESP_PHY_MULTIPLE_INIT_DATA_BIN), so this
     * default-sdkconfig sweep leaves them out. */
    puts("CAND scen-h sweep done");
    return ESP_OK;
}
#endif

#if defined(C3_MESH_SCENARIO_I) || defined(C3_MESH_SCENARIO_K) || defined(C3_MESH_SCENARIO_L) || defined(C3_MESH_SCENARIO_M) || defined(C3_MESH_SCENARIO_N) || defined(C3_MESH_SCENARIO_O) || defined(C3_MESH_SCENARIO_P) || defined(C3_MESH_SCENARIO_S) || defined(C3_MESH_SCENARIO_Y) || defined(C3_MESH_SCENARIO_Z1) || defined(C3_MESH_SCENARIO_Z3) || defined(C3_MESH_SCENARIO_Z4) || defined(C3_MESH_SCENARIO_Z5) || defined(C3_MESH_SCENARIO_Z6) || defined(C3_MESH_SCENARIO_Z7) || defined(C3_MESH_SCENARIO_Z9)
// Scenario i (coordinator-approved 2026-12-20): the libnet80211 timer handlers on ordinary events with
// the rig's own NetworkManager AP (channel 1, BSSID 02:43:33:50:52:01). The AP's SSID and PSK arrive as
// C3_MESH_SCEN_ROUTER / C3_MESH_SCEN_PSK (per-round random, never committed); no mesh is used. Host
// steps are "CANDHOST ap-down/ap-up" (capture-passive-pair HostActions: nmcli down/up of the AP).
// Steps: a passive scan of channels 1 and 6 only; a wrong-PSK connect (handshake timeout); a connect
// under modem sleep, then the AP goes away (beacon loss, probe and wake-null timeouts); a connect and
// normal disconnect, then the AP goes away and the cached AP is joined again (auth timeout).
#ifndef H_CALL
#define H_CALL(call, what) printf("CANDINFO scen-h %s err=0x%x\n", what, (unsigned)(call))
#endif
static volatile unsigned scen_i_conn, scen_i_disc;
static void scen_i_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    (void)base;
    (void)data;
    if (id == WIFI_EVENT_STA_CONNECTED)
        scen_i_conn++;
    else if (id == WIFI_EVENT_STA_DISCONNECTED)
        scen_i_disc++;
}

static bool scen_i_wait(volatile unsigned *counter, unsigned from, unsigned seconds)
{
    for (unsigned i = 0; i < seconds * 10; i++) {
        if (*counter != from)
            return true;
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return false;
}

static void scen_i_host(const char *action, const uint8_t *mac)
{
    printf("CANDHOST %s peer=%02x:%02x:%02x:%02x:%02x:%02x\n", action, mac[0], mac[1], mac[2], mac[3], mac[4],
           mac[5]);
}

static esp_err_t scen_i_config(const char *psk)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    strncpy((char *)cfg.sta.password, psk, sizeof cfg.sta.password - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 1;
    return esp_wifi_set_config(WIFI_IF_STA, &cfg);
}

#endif

#ifdef C3_MESH_SCENARIO_I
static esp_err_t timer_sweep_i(void)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-i tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-i tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    uint8_t mac[6];
    SCEN_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "scen-i mac");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");

    /* 1. Passive scan of channels 1 and 6 only (no probe requests); counted only. */
    wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                               .channel_bitmap.ghz_2_channels = (1u << 1) | (1u << 6)};
    H_CALL(esp_wifi_scan_start(&scan, true), "scan_start passive ch1+6");
    uint16_t found = 0;
    esp_wifi_scan_get_ap_num(&found);
    printf("CANDINFO scen-i scan count=%u\n", (unsigned)found);
    H_CALL(esp_wifi_clear_ap_list(), "clear_ap_list");

    /* 2. Wrong PSK: the 4-way handshake fails. */
    unsigned disc = scen_i_disc;
    H_CALL(scen_i_config("wrong-" C3_MESH_SCEN_PSK), "config wrong psk");
    H_CALL(esp_wifi_connect(), "connect wrong psk");
    printf("CANDINFO scen-i wrong-psk disconnected=%d\n", scen_i_wait(&scen_i_disc, disc, 40));
    vTaskDelay(pdMS_TO_TICKS(3000));
    H_CALL(esp_wifi_disconnect(), "disconnect after wrong psk");
    vTaskDelay(pdMS_TO_TICKS(1000));

    /* 3. Connect, modem sleep, then the AP goes away: beacon loss under PS. */
    unsigned conn = scen_i_conn;
    H_CALL(scen_i_config(C3_MESH_SCEN_PSK), "config psk");
    H_CALL(esp_wifi_connect(), "connect");
    bool joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-i joined=%d\n", joined);
    if (joined) {
        H_CALL(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "ps min modem");
        vTaskDelay(pdMS_TO_TICKS(5000));
        disc = scen_i_disc;
        scen_i_host("ap-down", mac);
        printf("CANDINFO scen-i beacon-loss disconnected=%d\n", scen_i_wait(&scen_i_disc, disc, 60));
        H_CALL(esp_wifi_disconnect(), "disconnect after beacon loss");
        H_CALL(esp_wifi_set_ps(WIFI_PS_NONE), "ps none");
        scen_i_host("ap-up", mac);
        vTaskDelay(pdMS_TO_TICKS(15000));
    }

    /* 4. Connect and disconnect normally (the AP stays cached), the AP goes away, join the cached AP. */
    conn = scen_i_conn;
    H_CALL(esp_wifi_connect(), "connect again");
    joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-i rejoined=%d\n", joined);
    if (joined) {
        H_CALL(esp_wifi_disconnect(), "disconnect normal");
        vTaskDelay(pdMS_TO_TICKS(2000));
        scen_i_host("ap-down", mac);
        vTaskDelay(pdMS_TO_TICKS(8000));
        disc = scen_i_disc;
        H_CALL(esp_wifi_connect(), "connect cached, AP gone");
        printf("CANDINFO scen-i auth-timeout disconnected=%d\n", scen_i_wait(&scen_i_disc, disc, 40));
        H_CALL(esp_wifi_disconnect(), "disconnect after auth timeout");
        scen_i_host("ap-up", mac);
        vTaskDelay(pdMS_TO_TICKS(3000));
    }
    /* 5. (round i2, coordinator-approved 2026-12-20) A passive scan of channels 1 and 6 while connected:
     * the scan leaves the home channel and returns between channels. */
    vTaskDelay(pdMS_TO_TICKS(12000));  /* the AP is back up */
    conn = scen_i_conn;
    H_CALL(esp_wifi_connect(), "connect for connected scan");
    joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-i connected-scan joined=%d\n", joined);
    if (joined) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        H_CALL(esp_wifi_scan_start(&scan, true), "scan_start passive ch1+6 connected");
        found = 0;
        esp_wifi_scan_get_ap_num(&found);
        printf("CANDINFO scen-i connected scan count=%u\n", (unsigned)found);
        H_CALL(esp_wifi_disconnect(), "disconnect after connected scan");
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO scen-i connects=%u disconnects=%u\n", scen_i_conn, scen_i_disc);
    puts("CAND scen-i sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_K
#include "esp_netif.h"
#include "esp_wifi_default.h"
// Scenario k (coordinator-approved 2026-12-20): lifecycle/config bodies on ordinary events with the rig's
// own NetworkManager AP (as scenario i: channel 1, per-round random C3_MESH_SCEN_ROUTER/_PSK, TX capped).
// k1: the default STA netif (esp_netif_create_default_wifi_sta) is attached, the board joins the AP, and a
//     static address set with the DHCP client stopped posts IP_EVENT_STA_GOT_IP, whose default handler
//     (esp_wifi/src/wifi_default.c) calls esp_wifi_internal_set_sta_ip. No DHCP and no IP traffic.
// k2: the rig AP goes down and the board runs its own WPA2 SoftAP on channel 1 with the same SSID and
//     PSK; the rig card ("CANDHOST softap-join-wrong") joins it with a wrong PSK, so the SoftAP's
//     4-way handshake fails and its authenticator deauthenticates the client (esp_wifi_ap_deauth_internal).
static volatile unsigned scen_k_got_ip, scen_k_ap_join, scen_k_ap_leave;
static void scen_k_on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    (void)data;
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP)
        scen_k_got_ip++;
    else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STACONNECTED)
        scen_k_ap_join++;
    else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STADISCONNECTED)
        scen_k_ap_leave++;
}

static esp_err_t scen_k_cap(const char *what)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-k %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static esp_err_t lifecycle_k(void)
{
    uint8_t mac[6];
    SCEN_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "scen-k mac");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_k_on_event, NULL), "scen", "events");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, scen_k_on_event, NULL), "scen", "events");

    /* k1. The default STA netif, a join, then a static address with the DHCP client stopped. */
    H_CALL(esp_netif_init(), "netif init");
    SCEN_CHECK(esp_wifi_stop(), "scen-k stop");
    esp_netif_t *sta = esp_netif_create_default_wifi_sta();
    printf("CAND scen-k default sta netif=%d\n", sta != NULL);
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-k sta");
    SCEN_CHECK(esp_wifi_start(), "scen-k start");
    ESP_RETURN_ON_ERROR(scen_k_cap("tx power sta"), "scen", "cap");
    unsigned conn = scen_i_conn;
    H_CALL(scen_i_config(C3_MESH_SCEN_PSK), "config psk");
    H_CALL(esp_wifi_connect(), "connect");
    bool joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-k joined=%d\n", joined);
    if (joined && sta != NULL) {
        unsigned got = scen_k_got_ip;
        H_CALL(esp_netif_dhcpc_stop(sta), "dhcpc stop");
        esp_netif_ip_info_t ip = {0};
        esp_netif_set_ip4_addr(&ip.ip, 192, 168, 213, 2);
        esp_netif_set_ip4_addr(&ip.netmask, 255, 255, 255, 0);
        esp_netif_set_ip4_addr(&ip.gw, 192, 168, 213, 1);
        H_CALL(esp_netif_set_ip_info(sta, &ip), "set static ip");
        printf("CAND scen-k got-ip=%d\n", scen_i_wait(&scen_k_got_ip, got, 5));
        vTaskDelay(pdMS_TO_TICKS(1000));
        H_CALL(esp_wifi_disconnect(), "disconnect");
        vTaskDelay(pdMS_TO_TICKS(1000));
    }

    /* k2. The rig AP goes down; the board's own WPA2 SoftAP; the rig card joins it with a wrong PSK. */
    scen_i_host("ap-down", mac);
    vTaskDelay(pdMS_TO_TICKS(5000));
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_AP), "scen-k ap mode");
    wifi_config_t ap = {0};
    memcpy(ap.ap.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    ap.ap.ssid_len = sizeof C3_MESH_SCEN_ROUTER - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.pairwise_cipher = WIFI_CIPHER_TYPE_CCMP;
    ap.ap.max_connection = 1;
    ap.ap.pmf_cfg.required = false;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-k ap config");
    ESP_RETURN_ON_ERROR(scen_k_cap("tx power ap"), "scen", "cap");
    vTaskDelay(pdMS_TO_TICKS(2000));
    unsigned joins = scen_k_ap_join, leaves = scen_k_ap_leave;
    scen_i_host("softap-join-wrong", mac);
    vTaskDelay(pdMS_TO_TICKS(40000));
    printf("CANDINFO scen-k softap joins=%u leaves=%u\n", scen_k_ap_join - joins, scen_k_ap_leave - leaves);
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-k back to sta");
    scen_i_host("ap-up", mac);
    vTaskDelay(pdMS_TO_TICKS(3000));

    esp_event_handler_unregister(IP_EVENT, IP_EVENT_STA_GOT_IP, scen_k_on_event);
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_k_on_event);
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    puts("CAND scen-k sweep done");
    return ESP_OK;
}
#endif

#if defined(C3_MESH_SCENARIO_L) || defined(C3_MESH_SCENARIO_M)
// Scenarios l and m, rounds k3 and k4 (coordinator-approved 2026-12-20): the station's Transition
// Disable handling, with the rig's own hostapd AP on channel 1 (security_ap profiles wpa3-sae-td and
// owe-td; per-round random SSID C3_MESH_SCEN_ROUTER and, for SAE, PSK C3_MESH_SCEN_PSK). The AP's
// 4-way handshake carries a Transition Disable KDE: 0x01 (WPA3-Personal) for l, 0x08 (Enhanced Open)
// for m. In l the AP also uses BIP-GMAC-256 and then sends one protected broadcast deauthentication
// to its own BSS ("CANDHOST bcast-deauth"), whose only member is the board.
static esp_err_t transition_disable_lm(void)
{
#ifdef C3_MESH_SCENARIO_L
    const char *tag = "scen-l";
#else
    const char *tag = "scen-m";
#endif
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-lm tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND %s tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", tag, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    uint8_t mac[6];
    SCEN_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "scen-lm mac");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");

    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 1;
    cfg.sta.pmf_cfg.capable = true;
    cfg.sta.pmf_cfg.required = true;
#ifdef C3_MESH_SCENARIO_L
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA3_PSK;
    cfg.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
#else
    cfg.sta.owe_enabled = 1;  /* without it the station refuses an OWE threshold ("OWE is not enabled") */
    cfg.sta.threshold.authmode = WIFI_AUTH_OWE;
#endif
    H_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "config");
    unsigned conn = scen_i_conn;
    H_CALL(esp_wifi_connect(), "connect");
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND %s joined=%d\n", tag, joined);
    if (joined) {
        vTaskDelay(pdMS_TO_TICKS(5000));
#ifdef C3_MESH_SCENARIO_L
        unsigned disc = scen_i_disc;
        scen_i_host("bcast-deauth", mac);
        printf("CANDINFO %s bcast-deauth disconnected=%d\n", tag, scen_i_wait(&scen_i_disc, disc, 20));
#endif
        H_CALL(esp_wifi_disconnect(), "disconnect");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO %s connects=%u disconnects=%u\n", tag, scen_i_conn, scen_i_disc);
    printf("CAND %s sweep done\n", tag);
    return ESP_OK;
}
#endif

#if defined(C3_MESH_SCENARIO_N) || defined(C3_MESH_SCENARIO_O)
#include "esp_private/wifi.h"
// Scenarios n and o (coordinator-approved 2026-12-20, libnet80211 item E): the legacy WEP (n) and TKIP
// (o) cipher bodies on ordinary traffic with the rig's own hostapd AP on channel 1 (security_ap profiles
// wep-hostapd and tkip-hostapd; per-round random SSID C3_MESH_SCEN_ROUTER; the WEP-104 key is the first
// 13 characters of C3_MESH_SCEN_PSK). The board joins, sends 20 data frames to the AP (local
// experimental EtherType 0x88b5, through esp_wifi_internal_tx), and the AP sends it 2 s of frames
// ("CANDHOST traffic", rig_traffic.py), then the board disconnects.
static esp_err_t legacy_cipher_no(void)
{
#ifdef C3_MESH_SCENARIO_N
    const char *tag = "scen-n";
#else
    const char *tag = "scen-o";
#endif
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-no tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND %s tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", tag, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    uint8_t mac[6];
    SCEN_CHECK(esp_wifi_get_mac(WIFI_IF_STA, mac), "scen-no mac");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");

    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 1;
#ifdef C3_MESH_SCENARIO_N
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, 13);
    cfg.sta.threshold.authmode = WIFI_AUTH_WEP;
#else
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    /* the station rates a TKIP-only RSN as WPA-PSK ("downgrading WPA2-PSK to WPA-PSK") */
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA_PSK;
#endif
    H_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "config");
    unsigned conn = scen_i_conn;
    H_CALL(esp_wifi_connect(), "connect");
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND %s joined=%d\n", tag, joined);
    if (joined) {
        wifi_ap_record_t ap = {0};
        H_CALL(esp_wifi_sta_get_ap_info(&ap), "ap info");
        static uint8_t frame[14 + 200];
        memcpy(frame, ap.bssid, 6);
        memcpy(frame + 6, mac, 6);
        frame[12] = 0x88;
        frame[13] = 0xb5;
        memcpy(frame + 14, "c3-legacy-cipher", 16);
        unsigned sent = 0;
        for (unsigned i = 0; i < 20; i++) {
            sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, sizeof frame) == ESP_OK;
            vTaskDelay(pdMS_TO_TICKS(20));
        }
        printf("CANDINFO %s uplink sent=%u\n", tag, sent);
        scen_i_host("traffic", mac);
        vTaskDelay(pdMS_TO_TICKS(6000));
        H_CALL(esp_wifi_disconnect(), "disconnect");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO %s connects=%u disconnects=%u\n", tag, scen_i_conn, scen_i_disc);
    printf("CAND %s sweep done\n", tag);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z1
#include "esp_private/wifi.h"
// Scenario z1 (coordinator-approved 2026-12-20/21, board queue item 1 (g) and bit 8; built with C3_ROM_OVERRIDE
// it is also item 2, the ROM override list on ordinary STA traffic). The rig's own hostapd AP (security_ap
// profile wpa2-plain: WPA2-PSK/CCMP, HT, WMM, channel 1, per-round random C3_MESH_SCEN_ROUTER/_PSK), TX capped
// at C3_MESH_SCEN_TX_DBM and read back after every start. Wi-Fi is re-initialised with hand-written public
// wifi_init_config_t fields (2026-12-18 and 2026-12-20 rulings) between phases:
//   0. the booted default config: join, an uplink burst, 2 s of AP-to-board frames ("CANDHOST traffic"), leave;
//   A. A-MSDU TX: amsdu_tx_enable = 1, ampdu_tx_enable = 0 (review 54's node premise), cache_tx_buf_num = 16 and
//      the cached-TX bit (1<<1) in feature_caps; join, uplink bursts of short frames, AP traffic, leave;
//   B. BSS max idle: feature_caps |= 1<<8; "CANDHOST ap-idle1" (the host restarts hostapd with bss_max_idle=1),
//      join and stay idle past several idle periods, leave; then "CANDHOST ap-idle2" (bss_max_idle=2,
//      protected keep-alive) and the same again.
// Uplink frames go to the AP's BSSID with the local experimental EtherType 0x88b5 through esp_wifi_internal_tx,
// as in scenarios n and o. Counts only.
#define Z1_CALL(call, what) printf("CANDINFO scen-z1 %s err=0x%x\n", what, (unsigned)(call))

static esp_err_t scen_z1_cap(const char *what)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z1 %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static esp_err_t scen_z1_reinit(wifi_init_config_t *init, const char *what)
{
    Z1_CALL(esp_wifi_stop(), "stop");
    Z1_CALL(esp_wifi_deinit(), "deinit");
    init->nvs_enable = 0;  /* as the diagnostic's own init: this image does not initialise NVS flash */
    SCEN_CHECK(esp_wifi_init(init), what);
    SCEN_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen-z1 storage");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z1 sta");
    SCEN_CHECK(esp_wifi_start(), "scen-z1 start");
    return scen_z1_cap(what);
}

static bool scen_z1_join(const char *what)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 2;
    Z1_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), what);
    unsigned conn = scen_i_conn;
    Z1_CALL(esp_wifi_connect(), what);
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND scen-z1 %s joined=%d\n", what, joined);
    return joined;
}

static void scen_z1_leave(void)
{
    unsigned disc = scen_i_disc;
    Z1_CALL(esp_wifi_disconnect(), "disconnect");
    scen_i_wait(&scen_i_disc, disc, 10);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

/* bursts x count frames of len bytes (14-byte Ethernet header included) back to back, then a pause. */
static void scen_z1_uplink(const char *what, unsigned bursts, unsigned count, unsigned len)
{
    wifi_ap_record_t ap = {0};
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    Z1_CALL(esp_wifi_sta_get_ap_info(&ap), "ap info");
    static uint8_t frame[1514];
    memset(frame, 0, sizeof frame);
    memcpy(frame, ap.bssid, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    memcpy(frame + 14, "c3-scen-z1", 10);
    unsigned sent = 0, busy = 0;
    for (unsigned b = 0; b < bursts; b++) {
        for (unsigned i = 0; i < count; i++) {
            esp_err_t err = esp_wifi_internal_tx(WIFI_IF_STA, frame, len);
            sent += err == ESP_OK;
            busy += err != ESP_OK;
        }
        vTaskDelay(pdMS_TO_TICKS(200));
    }
    printf("CANDINFO scen-z1 %s uplink sent=%u not_sent=%u\n", what, sent, busy);
}

static esp_err_t ap_features_z1(void)
{
    ESP_RETURN_ON_ERROR(scen_z1_cap("tx power"), "scen", "cap");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);

    /* 0. Ordinary STA traffic on the booted default config. */
    if (scen_z1_join("join default")) {
        scen_z1_uplink("default", 4, 50, 14 + 200);
        scen_i_host("traffic", mac);
        vTaskDelay(pdMS_TO_TICKS(6000));
        scen_z1_leave();
    }

    /* A. A-MSDU TX from a hand-written config. */
    wifi_init_config_t amsdu = WIFI_INIT_CONFIG_DEFAULT();
    amsdu.amsdu_tx_enable = 1;
    amsdu.ampdu_tx_enable = 0;
    amsdu.cache_tx_buf_num = 16;
    amsdu.feature_caps |= 1u << 1;  /* CONFIG_FEATURE_CACHE_TX_BUF_BIT */
    ESP_RETURN_ON_ERROR(scen_z1_reinit(&amsdu, "init amsdu"), "scen", "init amsdu");
    printf("CANDINFO scen-z1 amsdu feature_caps=0x%llx\n", (unsigned long long)amsdu.feature_caps);
    if (scen_z1_join("join amsdu")) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        scen_z1_uplink("amsdu short", 8, 32, 50);
        scen_z1_uplink("amsdu mixed", 4, 32, 14 + 400);
        scen_i_host("traffic", mac);
        vTaskDelay(pdMS_TO_TICKS(6000));
        Z1_CALL(esp_wifi_statis_dump(WIFI_STATIS_RXTX), "statis_dump amsdu");
        scen_z1_leave();
    }

    /* B. BSS max idle from a hand-written config, against hostapd bss_max_idle=1 then =2. */
    wifi_init_config_t idle = WIFI_INIT_CONFIG_DEFAULT();
    idle.feature_caps |= 1u << 8;  /* CONFIG_FEATURE_BSS_MAX_IDLE_BIT */
    ESP_RETURN_ON_ERROR(scen_z1_reinit(&idle, "init bss max idle"), "scen", "init idle");
    printf("CANDINFO scen-z1 idle feature_caps=0x%llx\n", (unsigned long long)idle.feature_caps);
    static const char *const idle_steps[] = {"ap-idle1", "ap-idle2"};
    for (unsigned s = 0; s < 2; s++) {
        scen_i_host(idle_steps[s], mac);
        vTaskDelay(pdMS_TO_TICKS(25000));  /* the host restarts hostapd */
        char what[32];
        snprintf(what, sizeof what, "join %s", idle_steps[s]);
        if (scen_z1_join(what)) {
            unsigned disc = scen_i_disc;
            vTaskDelay(pdMS_TO_TICKS(45000));  /* idle, connected, past several BSS max idle periods */
            printf("CANDINFO scen-z1 %s idle disconnected=%d\n", idle_steps[s], scen_i_disc != disc);
            scen_z1_leave();
        }
    }

    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO scen-z1 connects=%u disconnects=%u\n", scen_i_conn, scen_i_disc);
    puts("CAND scen-z1 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z3
#include "esp_smartconfig.h"
#include "esp_private/wifi.h"
// Scenario z3 (coordinator-approved 2026-12-21, board queue item 3: random-MAC STA A1-A3, plus the folded libpp
// feature_caps route F). F first: Wi-Fi re-initialised with feature_caps |= (1<<2)|(1<<3) (FTM initiator and
// responder bits, no FTM API call), a join to the rig AP, uplink, a hostapd BSS Transition Management request
// ("CANDHOST bss-tm", a unicast WNM action frame) and AP-to-board frames ("CANDHOST traffic"), leave. Then Wi-Fi is
// re-initialised with the
// public wifi_init_config_t fields privacy_enhancements = true and rmac_auto_reset_int = 1 (hour), then:
//   A1. join the rig's own hostapd AP (security_ap wpa2-plain, channel 1, per-round random SSID/passphrase), an
//       uplink of 20 frames, leave;
//   A2. join again (rejoin), leave;
//   A3. a manual country of channel 1 only (so every scan and sniffer hop stays on channel 1), then
//       esp_smartconfig_start (ESPTOUCH) with no phone until the first scan is done (SC_EVENT_SCAN_DONE), then
//       esp_smartconfig_stop. Counts only.
// TX capped at C3_MESH_SCEN_TX_DBM and read back after the start.
#define Z3_CALL(call, what) printf("CANDINFO scen-z3 %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_z3_sc_scan_done, scen_z3_sc_events;
static void scen_z3_on_sc(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    scen_z3_sc_events++;
    if (id == SC_EVENT_SCAN_DONE)
        scen_z3_sc_scan_done++;
}

static bool scen_z3_join(const char *what)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 2;
    Z3_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), what);
    unsigned conn = scen_i_conn;
    Z3_CALL(esp_wifi_connect(), what);
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND scen-z3 %s joined=%d\n", what, joined);
    return joined;
}

static void scen_z3_leave(void)
{
    unsigned disc = scen_i_disc;
    Z3_CALL(esp_wifi_disconnect(), "disconnect");
    scen_i_wait(&scen_i_disc, disc, 10);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

static esp_err_t scen_z3_start(wifi_init_config_t *init, const char *what)
{
    Z3_CALL(esp_wifi_stop(), "stop");
    Z3_CALL(esp_wifi_deinit(), "deinit");
    init->nvs_enable = 0;  /* as the diagnostic's own init: this image does not initialise NVS flash */
    SCEN_CHECK(esp_wifi_init(init), what);
    SCEN_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen-z3 storage");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z3 sta");
    SCEN_CHECK(esp_wifi_start(), "scen-z3 start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-z3 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z3 %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static void scen_z3_uplink(unsigned count)
{
    wifi_ap_record_t ap = {0};
    uint8_t mac[6];
    Z3_CALL(esp_wifi_sta_get_ap_info(&ap), "ap info");
    Z3_CALL(esp_wifi_get_mac(WIFI_IF_STA, mac), "mac");
    static uint8_t frame[14 + 100];
    memcpy(frame, ap.bssid, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    unsigned sent = 0;
    for (unsigned i = 0; i < count; i++) {
        sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, sizeof frame) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    printf("CANDINFO scen-z3 uplink sent=%u of %u\n", sent, count);
}

static esp_err_t rmac_sta_z3(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    uint8_t own[6];
    esp_wifi_get_mac(WIFI_IF_STA, own);
    /* F. feature_caps FTM bits 2 and 3 on ordinary traffic (no FTM API call): uplink, a hostapd BSS Transition
     * Management request (a unicast WNM action frame to the board) and AP-to-board frames. */
    wifi_init_config_t ftmbits = WIFI_INIT_CONFIG_DEFAULT();
    ftmbits.feature_caps |= (1u << 2) | (1u << 3);
    ESP_RETURN_ON_ERROR(scen_z3_start(&ftmbits, "init feature_caps ftm bits"), "scen", "init f");
    printf("CANDINFO scen-z3 f feature_caps=0x%llx\n", (unsigned long long)ftmbits.feature_caps);
    if (scen_z3_join("join f")) {
        scen_z3_uplink(50);
        scen_i_host("bss-tm", own);
        vTaskDelay(pdMS_TO_TICKS(4000));
        scen_i_host("traffic", own);
        vTaskDelay(pdMS_TO_TICKS(6000));
        scen_z3_uplink(20);
        scen_z3_leave();
    }
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.privacy_enhancements = true;
    init.rmac_auto_reset_int = 1;
    ESP_RETURN_ON_ERROR(scen_z3_start(&init, "init privacy rmac=1h"), "scen", "init a");

    /* A1. Join, uplink, leave. */
    if (scen_z3_join("join a1")) {
        scen_z3_uplink(20);
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_z3_leave();
    }
    /* A2. Rejoin. */
    if (scen_z3_join("join a2 rejoin")) {
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_z3_leave();
    }
    /* A3. Channel 1 only, then smartconfig (ESPTOUCH, no phone) until its first scan is done. */
    wifi_country_t country = {.cc = "01", .schan = 1, .nchan = 1, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    SCEN_CHECK(esp_wifi_set_country(&country), "scen-z3 country ch1 only");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(SC_EVENT, ESP_EVENT_ANY_ID, scen_z3_on_sc, NULL), "scen", "sc events");
    Z3_CALL(esp_smartconfig_set_type(SC_TYPE_ESPTOUCH), "smartconfig set type");
    smartconfig_start_config_t sc = SMARTCONFIG_START_CONFIG_DEFAULT();
    Z3_CALL(esp_smartconfig_start(&sc), "smartconfig start");
    for (unsigned i = 0; i < 300 && !scen_z3_sc_scan_done; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CANDINFO scen-z3 smartconfig scan_done=%u events=%u\n", scen_z3_sc_scan_done, scen_z3_sc_events);
    vTaskDelay(pdMS_TO_TICKS(2000));
    Z3_CALL(esp_smartconfig_stop(), "smartconfig stop");
    esp_event_handler_unregister(SC_EVENT, ESP_EVENT_ANY_ID, scen_z3_on_sc);
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO scen-z3 connects=%u disconnects=%u\n", scen_i_conn, scen_i_disc);
    puts("CAND scen-z3 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z4
#include "esp_rom_sys.h"
#include "esp_private/wifi.h"
// Scenario z4 (coordinator-approved, board queue item 4: hostapd profiles and the desk-b routes). The rig's own
// hostapd AP on channel 1 (per-round random SSID C3_MESH_SCEN_ROUTER and passphrase C3_MESH_SCEN_PSK; WEP-104 key
// = its first 13 characters) is reconfigured by the host before each step ("CANDHOST ap-<profile>"; the driver
// rewrites the hostapd config and restarts it): WEP shared-key; SAE with Transition Disable 0x02; WPA-PSK whose
// passphrase is asked from an unreachable RADIUS server during the 4-way handshake (wpa_psk_radius=3, server on
// 127.0.0.1); 802.11d with spectrum management required; a 10 s group rekey; vendor (pre-11n) HT capability and
// information elements via vendor_elements; HT40+ on channel 1 with an OBSS scan interval (brief); an open AP
// with a well-formed WAPI element (ID 68); a plain open AP (join, a scan during a scan, dynamic carrier sense);
// APSTA with the station on the WPA2 AP while the host moves it 1->6->1 (hostapd chan_switch); APSTA with a
// manual country of channels 1-5, then a SoftAP config on channel 6; last, a PMF-required AP: join, a board reset
// without deauthentication (esp_rom_software_reset_system), a rejoin after the reboot, the host restarts hostapd
// while the board is associated, and a last join. No injected or crafted frames; scans are
// passive on channel 1. TX capped at C3_MESH_SCEN_TX_DBM and read back after every start. Counts only.
#define Z4_CALL(call, what) printf("CANDINFO scen-z4 %s err=0x%x\n", what, (unsigned)(call))
static RTC_NOINIT_ATTR uint32_t scen_z4_reset_magic;
#define Z4_RESET_MAGIC 0xc3a4e5f6u

static esp_err_t scen_z4_cap(const char *what)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z4 %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static void scen_z4_host(const char *action)
{
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    scen_i_host(action, mac);
}

static void scen_z4_profile(const char *profile)
{
    scen_z4_host(profile);
    vTaskDelay(pdMS_TO_TICKS(20000));  /* the host rewrites the hostapd config and restarts it */
}

static wifi_config_t scen_z4_cfg(wifi_auth_mode_t mode)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    if (mode == WIFI_AUTH_WEP) {
        memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, 13);
    } else if (mode != WIFI_AUTH_OPEN) {
        memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    }
    cfg.sta.threshold.authmode = mode;
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 1;
    return cfg;
}

static bool scen_z4_join(wifi_config_t *cfg, const char *what, unsigned seconds)
{
    Z4_CALL(esp_wifi_set_config(WIFI_IF_STA, cfg), what);
    unsigned conn = scen_i_conn;
    Z4_CALL(esp_wifi_connect(), what);
    bool joined = scen_i_wait(&scen_i_conn, conn, seconds);
    printf("CAND scen-z4 %s joined=%d\n", what, joined);
    return joined;
}

static void scen_z4_leave(void)
{
    unsigned disc = scen_i_disc;
    Z4_CALL(esp_wifi_disconnect(), "disconnect");
    scen_i_wait(&scen_i_disc, disc, 10);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

static void scen_z4_uplink(unsigned count)
{
    wifi_ap_record_t ap = {0};
    uint8_t mac[6];
    if (esp_wifi_sta_get_ap_info(&ap) != ESP_OK)
        return;
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    static uint8_t frame[14 + 100];
    memcpy(frame, ap.bssid, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    unsigned sent = 0;
    for (unsigned i = 0; i < count; i++) {
        sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, sizeof frame) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    printf("CANDINFO scen-z4 uplink sent=%u of %u\n", sent, count);
}

/* Join and stay, then leave: a step on one host profile. */
static void scen_z4_simple(const char *profile, wifi_auth_mode_t mode, unsigned stay_s)
{
    scen_z4_profile(profile);
    wifi_config_t cfg = scen_z4_cfg(mode);
    if (mode == WIFI_AUTH_WPA3_PSK) {
        cfg.sta.pmf_cfg.required = true;
        cfg.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    }
    char what[40];
    snprintf(what, sizeof what, "join %s", profile);
    if (scen_z4_join(&cfg, what, 30)) {
        scen_z4_uplink(10);
        vTaskDelay(pdMS_TO_TICKS(stay_s * 1000));
        scen_z4_leave();
    }
}

static esp_err_t scen_z4_pmf_join(const char *what)
{
    wifi_config_t cfg = scen_z4_cfg(WIFI_AUTH_WPA2_PSK);
    cfg.sta.pmf_cfg.required = true;
    return scen_z4_join(&cfg, what, 40) ? ESP_OK : ESP_FAIL;
}

static esp_err_t profiles_z4(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    ESP_RETURN_ON_ERROR(scen_z4_cap("tx power"), "scen", "cap");
    if (scen_z4_reset_magic == Z4_RESET_MAGIC) {
        /* After the reset without deauthentication: the PMF AP still holds the old association. Rejoin, then
         * the host restarts hostapd while the board is associated, and the board joins again. */
        scen_z4_reset_magic = 0;
        puts("CAND scen-z4 after reset without deauth");
        bool back = scen_z4_pmf_join("join pmf after reset") == ESP_OK;
        printf("CANDINFO scen-z4 rejoined after reset=%d\n", back);
        if (back) {
            scen_z4_uplink(10);
            unsigned disc = scen_i_disc;
            scen_z4_host("ap-restart");
            bool lost = scen_i_wait(&scen_i_disc, disc, 40);
            printf("CANDINFO scen-z4 hostapd restart disconnected=%d\n", lost);
            if (!lost) {
                scen_z4_uplink(10);  /* traffic to the restarted AP, which holds no keys for the board */
                lost = scen_i_wait(&scen_i_disc, disc, 20);
                printf("CANDINFO scen-z4 hostapd restart disconnected after traffic=%d\n", lost);
            }
            if (!lost) {
                scen_z4_leave();
            }
            vTaskDelay(pdMS_TO_TICKS(3000));
            if (scen_z4_pmf_join("rejoin ap-pmf after restart") == ESP_OK) {
                scen_z4_uplink(10);
                scen_z4_leave();
            }
        }
        esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
        puts("CAND scen-z4 sweep done");
        return ESP_OK;
    }

    /* 1-8. hostapd profiles. */
    scen_z4_simple("ap-wepshared", WIFI_AUTH_WEP, 3);
    scen_z4_simple("ap-saetd2", WIFI_AUTH_WPA3_PSK, 3);
    {
        scen_z4_profile("ap-radius");
        wifi_config_t cfg = scen_z4_cfg(WIFI_AUTH_WPA2_PSK);
        unsigned disc = scen_i_disc;
        bool joined = scen_z4_join(&cfg, "join ap-radius", 40);
        printf("CANDINFO scen-z4 ap-radius disconnected=%d\n", scen_i_disc != disc);
        if (joined)
            scen_z4_leave();
        else
            Z4_CALL(esp_wifi_disconnect(), "disconnect radius");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
    scen_z4_simple("ap-11d", WIFI_AUTH_WPA2_PSK, 5);
    scen_z4_simple("ap-rekey", WIFI_AUTH_WPA2_PSK, 35);
    scen_z4_simple("ap-vndht", WIFI_AUTH_WPA2_PSK, 3);
    scen_z4_simple("ap-ht40", WIFI_AUTH_WPA2_PSK, 10);
    scen_z4_simple("ap-wapi", WIFI_AUTH_OPEN, 3);

    /* 9. Open AP: join (wake-null), a scan during a scan, dynamic carrier sense. */
    scen_z4_profile("ap-open");
    {
        wifi_config_t cfg = scen_z4_cfg(WIFI_AUTH_OPEN);
        Z4_CALL(esp_wifi_set_dynamic_cs(true), "set_dynamic_cs on");
        if (scen_z4_join(&cfg, "join ap-open", 30)) {
            scen_z4_uplink(10);
            Z4_CALL(esp_wifi_set_ps(WIFI_PS_MAX_MODEM), "set_ps max modem");
            vTaskDelay(pdMS_TO_TICKS(5000));
            Z4_CALL(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "set_ps min modem");
            wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 300};
            Z4_CALL(esp_wifi_scan_start(&scan, false), "scan 1 async");
            Z4_CALL(esp_wifi_scan_start(&scan, false), "scan 2 during scan 1");
            vTaskDelay(pdMS_TO_TICKS(2000));
            Z4_CALL(esp_wifi_clear_ap_list(), "clear_ap_list");
            scen_z4_leave();
        }
        Z4_CALL(esp_wifi_set_dynamic_cs(false), "set_dynamic_cs off");
    }

    /* 10. APSTA: the station on the WPA2 AP while the host moves the AP 1->6->1. */
    scen_z4_profile("ap-plain");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-z4 apsta");
    wifi_config_t ap = {0};
    static const char ap_ssid[] = C3_MESH_SCEN_ROUTER "-z";
    memcpy(ap.ap.ssid, ap_ssid, sizeof ap_ssid - 1);
    ap.ap.ssid_len = sizeof ap_ssid - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.max_connection = 1;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-z4 ap config ch1");
    ESP_RETURN_ON_ERROR(scen_z4_cap("tx power apsta"), "scen", "cap");
    {
        wifi_config_t cfg = scen_z4_cfg(WIFI_AUTH_WPA2_PSK);
        if (scen_z4_join(&cfg, "join apsta csa", 30)) {
            uint8_t primary = 0;
            wifi_second_chan_t second;
            scen_z4_host("csa");
            vTaskDelay(pdMS_TO_TICKS(8000));
            esp_wifi_get_channel(&primary, &second);
            printf("CANDINFO scen-z4 after csa channel=%u\n", primary);
            scen_z4_host("csa-back");
            vTaskDelay(pdMS_TO_TICKS(8000));
            esp_wifi_get_channel(&primary, &second);
            printf("CANDINFO scen-z4 after csa-back channel=%u\n", primary);
            scen_z4_leave();
        }
    }

    /* 11. APSTA with a manual country of channels 1-5, then a SoftAP config on channel 6. */
    wifi_country_t country = {.cc = "01", .schan = 1, .nchan = 5, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    Z4_CALL(esp_wifi_set_country(&country), "set_country 1-5 manual");
    ap.ap.channel = 6;
    Z4_CALL(esp_wifi_set_config(WIFI_IF_AP, &ap), "ap config ch6 under country 1-5");
    uint8_t primary = 0;
    wifi_second_chan_t second;
    esp_wifi_get_channel(&primary, &second);
    printf("CANDINFO scen-z4 country 1-5 channel=%u\n", primary);
    vTaskDelay(pdMS_TO_TICKS(2000));
    wifi_country_t us = {.cc = "US", .schan = 1, .nchan = 11, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    Z4_CALL(esp_wifi_set_country(&us), "set_country US manual");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z4 back to sta");
    ESP_RETURN_ON_ERROR(scen_z4_cap("tx power sta"), "scen", "cap");

    /* 12. PMF required: join, then a reset without deauthentication; after the reboot the board joins again, the
     * host restarts hostapd while it is associated, and it joins once more (the branch at the top). */
    scen_z4_profile("ap-pmf");
    if (scen_z4_pmf_join("join ap-pmf") == ESP_OK) {
        scen_z4_uplink(10);
        {
            puts("CAND scen-z4 reset without deauth");
            fflush(stdout);
#ifdef C3_COVERAGE
            /* The reset loses the coverage table: dump this boot's first callers now (coverage_report.py
             * pools every COVER line of the log; the second boot ends with the usual dump). */
            for (size_t i = 0; i < COVER_SLOTS; i++) {
                if (cover[i].function) {
                    printf("COVER fn=0x%08" PRIxPTR " caller=0x%08" PRIxPTR "\n", cover[i].function, cover[i].caller);
                }
            }
#endif
            fflush(stdout);
            vTaskDelay(pdMS_TO_TICKS(500));
            scen_z4_reset_magic = Z4_RESET_MAGIC;
            esp_rom_software_reset_system();
        }
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    puts("CAND scen-z4 pmf steps incomplete");
    puts("CAND scen-z4 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z5
#include "esp_private/wifi.h"
// Scenario z5 (coordinator-approved 2026-12-21, board queue item 5): the board's own SoftAP on channel 1 (SSID
// C3_MESH_SCEN_ROUTER, passphrase C3_MESH_SCEN_PSK, per-round random) with our own stations: the peer C3
// (C3_SCEN_QR_PEER_BYTES; targets/esp32c3/wifi-peer with C3_PEER_STA_RELAY: LR bit on, rejoins when dropped, sends
// a frame every 200 ms to the rig card) and the rig card, which the host joins with nmcli ("CANDHOST rig-join",
// "rig-join-ps" with NetworkManager power save on, "rig-join-sae", "rig-leave"). Steps: (1) WPA2: both stations
// join, the peer's frames to the rig card are relayed for 10 s; (2) the rig card rejoins in power save and the
// SoftAP sends it a downlink burst; (3) the SoftAP turns WPA3-SAE (PMF required): the peer and the rig card join
// with SAE; (4) the LR protocol bit on the SoftAP: the peer rejoins with LR on both ends, downlink to it. TX capped at
// C3_MESH_SCEN_TX_DBM and read back after every SoftAP (re)configuration. Counts only.
#define Z5_CALL(call, what) printf("CANDINFO scen-z5 %s err=0x%x\n", what, (unsigned)(call))
static const uint8_t scen_z5_peer[6] = {C3_SCEN_QR_PEER_BYTES};
static uint8_t scen_z5_rig[6];
static volatile bool scen_z5_peer_in, scen_z5_rig_in;
static volatile unsigned scen_z5_joins, scen_z5_leaves;
static void scen_z5_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id == WIFI_EVENT_AP_STACONNECTED) {
        const wifi_event_ap_staconnected_t *e = data;
        scen_z5_joins++;
        if (memcmp(e->mac, scen_z5_peer, 6) == 0) {
            scen_z5_peer_in = true;
        } else {
            memcpy(scen_z5_rig, e->mac, 6);
            scen_z5_rig_in = true;
        }
    } else if (id == WIFI_EVENT_AP_STADISCONNECTED) {
        const wifi_event_ap_stadisconnected_t *e = data;
        scen_z5_leaves++;
        if (memcmp(e->mac, scen_z5_peer, 6) == 0)
            scen_z5_peer_in = false;
        else
            scen_z5_rig_in = false;
    }
}

static bool scen_z5_wait(volatile bool *flag, bool want, unsigned seconds)
{
    for (unsigned i = 0; i < seconds * 10 && *flag != want; i++)
        vTaskDelay(pdMS_TO_TICKS(100));
    return *flag == want;
}

static esp_err_t scen_z5_ap(wifi_auth_mode_t mode, const char *what)
{
    wifi_config_t ap = {0};
    memcpy(ap.ap.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    ap.ap.ssid_len = sizeof C3_MESH_SCEN_ROUTER - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = mode;
    ap.ap.max_connection = 2;
    if (mode == WIFI_AUTH_WPA3_PSK) {
        ap.ap.pmf_cfg.required = true;
        ap.ap.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    }
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), what);
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z5 %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static void scen_z5_host(const char *action)
{
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_AP, mac);
    scen_i_host(action, mac);
}

static void scen_z5_downlink(const uint8_t *to, unsigned bursts, const char *what)
{
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_AP, mac);
    static uint8_t frame[14 + 200];
    memcpy(frame, to, 6);
    memcpy(frame + 6, mac, 6);
    frame[12] = 0x88;
    frame[13] = 0xb5;
    unsigned sent = 0, tried = 0;
    for (unsigned b = 0; b < bursts; b++) {
        for (unsigned i = 0; i < 20; i++, tried++)
            sent += esp_wifi_internal_tx(WIFI_IF_AP, frame, sizeof frame) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CANDINFO scen-z5 %s downlink sent=%u of %u\n", what, sent, tried);
}

static void scen_z5_counts(const char *when)
{
    wifi_sta_list_t list = {0};
    Z5_CALL(esp_wifi_ap_get_sta_list(&list), "ap_get_sta_list");
    printf("CANDINFO scen-z5 %s stations=%d peer=%d rig=%d joins=%u leaves=%u\n", when, list.num, scen_z5_peer_in,
           scen_z5_rig_in, scen_z5_joins, scen_z5_leaves);
}

static esp_err_t softap_stations_z5(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_z5_on_wifi, NULL), "scen", "events");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_AP), "scen-z5 ap mode");
    ESP_RETURN_ON_ERROR(scen_z5_ap(WIFI_AUTH_WPA2_PSK, "softap wpa2"), "scen", "ap");

    /* 1. WPA2: the peer and the rig card join; the peer's frames to the rig card are relayed. */
    printf("CAND scen-z5 peer joined=%d\n", scen_z5_wait(&scen_z5_peer_in, true, 90));
    scen_z5_host("rig-join");
    printf("CAND scen-z5 rig joined=%d\n", scen_z5_wait(&scen_z5_rig_in, true, 60));
    vTaskDelay(pdMS_TO_TICKS(10000));
    scen_z5_counts("relay");

    /* 2. The rig card in power save, a downlink burst to it. */
    if (scen_z5_rig_in) {
        scen_z5_host("rig-join-ps");
        scen_z5_wait(&scen_z5_rig_in, false, 20);
        printf("CAND scen-z5 rig ps joined=%d\n", scen_z5_wait(&scen_z5_rig_in, true, 60));
        vTaskDelay(pdMS_TO_TICKS(5000));
        if (scen_z5_rig_in) {
            uint8_t rig[6];
            memcpy(rig, scen_z5_rig, 6);
            scen_z5_downlink(rig, 10, "rig ps");
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
        scen_z5_counts("ps");
    }
    scen_z5_host("rig-leave");
    scen_z5_wait(&scen_z5_rig_in, false, 20);

    /* 3. WPA3-SAE SoftAP: the peer and the rig card join with SAE. */
    ESP_RETURN_ON_ERROR(scen_z5_ap(WIFI_AUTH_WPA3_PSK, "softap sae"), "scen", "ap sae");
    scen_z5_wait(&scen_z5_peer_in, false, 10);
    printf("CAND scen-z5 peer sae joined=%d\n", scen_z5_wait(&scen_z5_peer_in, true, 90));
    scen_z5_host("rig-join-sae");
    printf("CAND scen-z5 rig sae joined=%d\n", scen_z5_wait(&scen_z5_rig_in, true, 60));
    vTaskDelay(pdMS_TO_TICKS(8000));
    scen_z5_counts("sae");
    scen_z5_host("rig-leave");
    scen_z5_wait(&scen_z5_rig_in, false, 20);

    /* 4. WPA2 with the LR bit on the SoftAP: the peer rejoins with LR on both ends. */
    ESP_RETURN_ON_ERROR(scen_z5_ap(WIFI_AUTH_WPA2_PSK, "softap wpa2 again"), "scen", "ap");
    Z5_CALL(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N |
                                              WIFI_PROTOCOL_LR), "set_protocol ap bgn+lr");
    scen_z5_wait(&scen_z5_peer_in, false, 10);
    printf("CAND scen-z5 peer lr joined=%d\n", scen_z5_wait(&scen_z5_peer_in, true, 90));
    if (scen_z5_peer_in) {
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_z5_downlink(scen_z5_peer, 5, "peer lr");
        vTaskDelay(pdMS_TO_TICKS(5000));
    }
    scen_z5_counts("lr");
    Z5_CALL(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N),
            "set_protocol ap bgn");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z5 back to sta");
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_z5_on_wifi);
    puts("CAND scen-z5 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z6
#include "esp_private/wifi.h"
// Scenario z6 (coordinator-approved, board queue item 6): CSI from a hand-written wifi_init_config_t
// (csi_enable = 1). Wi-Fi is re-initialised, the CSI config and receive callback are set and CSI is turned on;
// the board joins the rig's own hostapd AP (security_ap wpa2-plain, channel 1, per-round random SSID and
// passphrase), sends uplink frames and receives 4 s of AP-to-board frames ("CANDHOST traffic"); CSI is turned off,
// the config changed and CSI turned on and off again; the board leaves. The callback only counts (no CSI data is
// kept or printed). TX capped at C3_MESH_SCEN_TX_DBM and read back after the start.
#define Z6_CALL(call, what) printf("CANDINFO scen-z6 %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_z6_csi;
static void scen_z6_csi_cb(void *ctx, wifi_csi_info_t *info)
{
    (void)ctx;
    (void)info;
    scen_z6_csi++;  /* counted only, never stored */
}

static esp_err_t csi_z6(void)
{
    Z6_CALL(esp_wifi_stop(), "stop");
    Z6_CALL(esp_wifi_deinit(), "deinit");
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.csi_enable = 1;
    init.nvs_enable = 0;  /* as the diagnostic's own init: this image does not initialise NVS flash */
    SCEN_CHECK(esp_wifi_init(&init), "scen-z6 init csi_enable=1");
    SCEN_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen-z6 storage");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z6 sta");
    SCEN_CHECK(esp_wifi_start(), "scen-z6 start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-z6 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z6 tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");

    wifi_csi_config_t csi = {.lltf_en = true, .htltf_en = true, .stbc_htltf2_en = true, .ltf_merge_en = true,
                             .channel_filter_en = true, .manu_scale = false};
    Z6_CALL(esp_wifi_set_csi_config(&csi), "set_csi_config");
    Z6_CALL(esp_wifi_set_csi_rx_cb(scen_z6_csi_cb, NULL), "set_csi_rx_cb");
    Z6_CALL(esp_wifi_set_csi(true), "set_csi on");

    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 2;
    Z6_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "config");
    unsigned conn = scen_i_conn;
    Z6_CALL(esp_wifi_connect(), "connect");
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND scen-z6 joined=%d\n", joined);
    if (joined) {
        wifi_ap_record_t ap = {0};
        uint8_t mac[6];
        Z6_CALL(esp_wifi_sta_get_ap_info(&ap), "ap info");
        esp_wifi_get_mac(WIFI_IF_STA, mac);
        static uint8_t frame[14 + 100];
        memcpy(frame, ap.bssid, 6);
        memcpy(frame + 6, mac, 6);
        frame[12] = 0x88;
        frame[13] = 0xb5;
        unsigned sent = 0;
        for (unsigned i = 0; i < 50; i++) {
            sent += esp_wifi_internal_tx(WIFI_IF_STA, frame, sizeof frame) == ESP_OK;
            vTaskDelay(pdMS_TO_TICKS(20));
        }
        printf("CANDINFO scen-z6 uplink sent=%u\n", sent);
        scen_i_host("traffic", mac);
        vTaskDelay(pdMS_TO_TICKS(6000));
        printf("CANDINFO scen-z6 csi callbacks=%u\n", scen_z6_csi);
        Z6_CALL(esp_wifi_set_csi(false), "set_csi off");
        csi.ltf_merge_en = false;
        csi.channel_filter_en = false;
        csi.manu_scale = true;
        csi.shift = 4;
        Z6_CALL(esp_wifi_set_csi_config(&csi), "set_csi_config manual scale");
        Z6_CALL(esp_wifi_set_csi(true), "set_csi on again");
        vTaskDelay(pdMS_TO_TICKS(3000));
        Z6_CALL(esp_wifi_set_csi(false), "set_csi off again");
        unsigned disc = scen_i_disc;
        Z6_CALL(esp_wifi_disconnect(), "disconnect");
        scen_i_wait(&scen_i_disc, disc, 10);
    }
    printf("CANDINFO scen-z6 csi callbacks total=%u\n", scen_z6_csi);
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    puts("CAND scen-z6 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z7
#include "esp_private/wifi.h"
#include "freertos/semphr.h"
// Scenario z7 (n80-triage board queue Q1, coordinator-approved 2026-12-21; phase C is round apiz6, phase A is left out). The rig's own
// hostapd AP on channel 1 (per-round random SSID C3_MESH_SCEN_ROUTER and passphrase C3_MESH_SCEN_PSK), reconfigured
// by the host before phases H, W and B ("CANDHOST ap-<profile>"). TX capped at C3_MESH_SCEN_TX_DBM and read back after
// every start. Counts only.
//   (Q1 phase A is left out: coordinator decision, 2026-12-21.)
//   S. Re-init with the default config; join; a normal-priority task streams uplink frames while the board runs a
//      passive scan of channels 1 and 6 with a 30 ms home-channel dwell, three times.
//   H. hostapd with ieee80211d, ieee80211h and spectrum management required (channel 1); join.
//   W. hostapd SAE; one join with a wrong (throwaway) passphrase: the SAE authentication times out.
//   B. hostapd WPA2; APSTA: the station joins, then a manual country US channels 1-5, then a SoftAP config on
//      channel 6.
#define Z7_CALL(call, what) printf("CANDINFO scen-z7 %s err=0x%x\n", what, (unsigned)(call))
static uint8_t scen_z7_frame[14 + 36];
static volatile bool scen_z7_stream;
static volatile unsigned scen_z7_sent, scen_z7_busy;
static SemaphoreHandle_t scen_z7_done;

static esp_err_t scen_z7_start(wifi_init_config_t *init, const char *what)
{
    Z7_CALL(esp_wifi_stop(), "stop");
    Z7_CALL(esp_wifi_deinit(), "deinit");
    init->nvs_enable = 0;  /* as the diagnostic's own init: this image does not initialise NVS flash */
    SCEN_CHECK(esp_wifi_init(init), what);
    SCEN_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen-z7 storage");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z7 sta");
    SCEN_CHECK(esp_wifi_start(), "scen-z7 start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z7 %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static bool scen_z7_join(const char *psk, const char *what, uint8_t retries)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    strncpy((char *)cfg.sta.password, psk, sizeof cfg.sta.password - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = retries;
    cfg.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    cfg.sta.pmf_cfg.capable = true;
    Z7_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), what);
    unsigned conn = scen_i_conn;
    Z7_CALL(esp_wifi_connect(), what);
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND scen-z7 %s joined=%d\n", what, joined);
    return joined;
}

static void scen_z7_leave(void)
{
    unsigned disc = scen_i_disc;
    Z7_CALL(esp_wifi_disconnect(), "disconnect");
    scen_i_wait(&scen_i_disc, disc, 10);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

static void scen_z7_frame_init(void)
{
    wifi_ap_record_t ap = {0};
    uint8_t mac[6];
    esp_wifi_sta_get_ap_info(&ap);
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    memcpy(scen_z7_frame, ap.bssid, 6);
    memcpy(scen_z7_frame + 6, mac, 6);
    scen_z7_frame[12] = 0x88;
    scen_z7_frame[13] = 0xb5;
}

static void scen_z7_streamer(void *arg)
{
    (void)arg;
    while (scen_z7_stream) {
        if (esp_wifi_internal_tx(WIFI_IF_STA, scen_z7_frame, sizeof scen_z7_frame) == ESP_OK)
            scen_z7_sent++;
        else
            scen_z7_busy++;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    xSemaphoreGive(scen_z7_done);
    vTaskDelete(NULL);
}

static void scen_z7_host(const char *action)
{
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    scen_i_host(action, mac);
    vTaskDelay(pdMS_TO_TICKS(20000));  /* the host rewrites the hostapd config and restarts it */
}

static esp_err_t triage_q1_z7(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    scen_z7_done = xSemaphoreCreateBinary();
    ESP_RETURN_ON_FALSE(scen_z7_done, ESP_ERR_NO_MEM, "scen", "semaphore");

    /* S. Passive scans of channels 1 and 6 with a home-channel dwell while streaming. */
    wifi_init_config_t plain = WIFI_INIT_CONFIG_DEFAULT();
    ESP_RETURN_ON_ERROR(scen_z7_start(&plain, "init default"), "scen", "init s");
    if (scen_z7_join(C3_MESH_SCEN_PSK, "join s", 2)) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        scen_z7_frame_init();
        scen_z7_sent = scen_z7_busy = 0;
        scen_z7_stream = true;
        xTaskCreate(scen_z7_streamer, "z7stream", 3072, NULL, tskIDLE_PRIORITY + 2, NULL);
        wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                                   .home_chan_dwell_time = 30,
                                   .channel_bitmap.ghz_2_channels = (1u << 1) | (1u << 6)};
        for (unsigned n = 0; n < 3; n++) {
            Z7_CALL(esp_wifi_scan_start(&scan, true), "scan passive ch1+6 dwell 30 while streaming");
            uint16_t found = 0;
            esp_wifi_scan_get_ap_num(&found);
            printf("CANDINFO scen-z7 s scan %u count=%u\n", n, (unsigned)found);
            esp_wifi_clear_ap_list();
        }
        scen_z7_stream = false;
        xSemaphoreTake(scen_z7_done, pdMS_TO_TICKS(5000));
        printf("CANDINFO scen-z7 s stream sent=%u not_sent=%u\n", scen_z7_sent, scen_z7_busy);
        scen_z7_leave();
    }

    /* H. 802.11d/h with spectrum management required. */
    scen_z7_host("ap-h");
    if (scen_z7_join(C3_MESH_SCEN_PSK, "join h", 2)) {
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_z7_leave();
    }

    /* W. SAE with a wrong passphrase, one attempt. */
    scen_z7_host("ap-sae");
    {
        unsigned disc = scen_i_disc;
        bool joined = scen_z7_join("wrong-" C3_MESH_SCEN_PSK, "join w wrong sae", 0);
        printf("CANDINFO scen-z7 w disconnected=%d\n", scen_i_wait(&scen_i_disc, disc, 30));
        if (joined)
            scen_z7_leave();
        else
            Z7_CALL(esp_wifi_disconnect(), "disconnect w");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }

    /* B. APSTA: the station in RUN, a manual country US 1-5, then a SoftAP config on channel 6. */
    scen_z7_host("ap-plain");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-z7 apsta");
    wifi_config_t ap = {0};
    static const char ap_ssid[] = C3_MESH_SCEN_ROUTER "-7";
    memcpy(ap.ap.ssid, ap_ssid, sizeof ap_ssid - 1);
    ap.ap.ssid_len = sizeof ap_ssid - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.max_connection = 1;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-z7 ap config ch1");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-z7 tx power apsta");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z7 tx power apsta readback_qdbm=%d ok=%d\n", power, power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    if (scen_z7_join(C3_MESH_SCEN_PSK, "join b apsta", 2)) {
        vTaskDelay(pdMS_TO_TICKS(3000));
        wifi_country_t us15 = {.cc = "US", .schan = 1, .nchan = 5, .policy = WIFI_COUNTRY_POLICY_MANUAL};
        Z7_CALL(esp_wifi_set_country(&us15), "set_country US 1-5 manual");
        ap.ap.channel = 6;
        Z7_CALL(esp_wifi_set_config(WIFI_IF_AP, &ap), "ap config ch6 under US 1-5");
        uint8_t primary = 0;
        wifi_second_chan_t second;
        esp_wifi_get_channel(&primary, &second);
        printf("CANDINFO scen-z7 b channel=%u\n", primary);
        vTaskDelay(pdMS_TO_TICKS(2000));
        scen_z7_leave();
    }
    wifi_country_t us = {.cc = "US", .schan = 1, .nchan = 11, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    Z7_CALL(esp_wifi_set_country(&us), "set_country US manual");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z7 back to sta");

    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO scen-z7 connects=%u disconnects=%u\n", scen_i_conn, scen_i_disc);
    puts("CAND scen-z7 sweep done");
    return ESP_OK;
}
#endif

#if defined(C3_MESH_SCENARIO_Z8) || defined(C3_MESH_SCENARIO_PQ2)
#include "esp_netif.h"
#include "esp_private/wifi.h"
// Scenario z8 (n80-triage Q2, coordinator-approved 2026-12-21, without the A-MSDU high-priority sender, which the
// coordinator left out after the z7 safety stop): the board's own SoftAP on channel 1 (WPA2-PSK, PMF required, LR
// protocol bit, max 4 stations; per-round random SSID C3_MESH_SCEN_ROUTER and passphrase C3_MESH_SCEN_PSK) with the
// default AP netif attached (an AP receive callback registered), and two of our own C3 stations (wifi-peer
// C3_PEER_STA_RELAY, retail images): each sends a frame every 200 ms to the other station; the lead (C3_SCEN_QR_PEER,
// C3_PEER_Q2_LEAD) also sends every fifth frame to broadcast, sends 10 ESP-NOW frames to this SoftAP 5 s after it
// joins, runs max-modem power save with listen interval 10, and 75 s after its first join resets without
// deauthentication and rejoins. The board sends the lead 300 unicast frames as fast as the queue accepts while
// it sleeps. TX capped at C3_MESH_SCEN_TX_DBM and read back. Counts only.
// Scenario pq2 (libpp triage board queue Q2+pp) is z8 plus a last step: with the stations associated, this board's
// STA joins the rig's own hostapd AP on channel 6 (SSID C3_MESH_SCEN_ROUTER "-h", same passphrase), so the SoftAP
// moves from channel 1 to 6 with a channel switch announcement and walks its associated stations.
#define Z8_CALL(call, what) printf("CANDINFO scen-z8 %s err=0x%x\n", what, (unsigned)(call))
static const uint8_t scen_z8_lead[6] = {C3_SCEN_QR_PEER_BYTES};
static volatile unsigned scen_z8_lead_joins, scen_z8_other_joins, scen_z8_leaves;
static volatile bool scen_z8_lead_in, scen_z8_other_in;
static volatile unsigned scen_z8_sta_conn;
static void scen_z8_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id == WIFI_EVENT_STA_CONNECTED) {
        scen_z8_sta_conn++;
    } else if (id == WIFI_EVENT_AP_STACONNECTED) {
        const wifi_event_ap_staconnected_t *e = data;
        if (memcmp(e->mac, scen_z8_lead, 6) == 0) {
            scen_z8_lead_joins++;
            scen_z8_lead_in = true;
        } else {
            scen_z8_other_joins++;
            scen_z8_other_in = true;
        }
    } else if (id == WIFI_EVENT_AP_STADISCONNECTED) {
        const wifi_event_ap_stadisconnected_t *e = data;
        scen_z8_leaves++;
        if (memcmp(e->mac, scen_z8_lead, 6) == 0)
            scen_z8_lead_in = false;
        else
            scen_z8_other_in = false;
    }
}

static bool scen_z8_wait(volatile unsigned *counter, unsigned at_least, unsigned seconds)
{
    for (unsigned i = 0; i < seconds * 10 && *counter < at_least; i++)
        vTaskDelay(pdMS_TO_TICKS(100));
    return *counter >= at_least;
}

static esp_err_t softap_two_stations_z8(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_z8_on_wifi, NULL), "scen", "events");
    Z8_CALL(esp_netif_init(), "netif init");
    esp_netif_t *netif = esp_netif_create_default_wifi_ap();
    printf("CANDINFO scen-z8 default ap netif=%d\n", netif != NULL);
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_AP), "scen-z8 ap mode");
    Z8_CALL(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR),
            "set_protocol ap bgn+lr");
    wifi_config_t ap = {0};
    memcpy(ap.ap.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    ap.ap.ssid_len = sizeof C3_MESH_SCEN_ROUTER - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.pmf_cfg.required = true;
    ap.ap.max_connection = 4;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-z8 softap config");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-z8 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z8 tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");

    /* 1-3. Both stations join; relay both ways and broadcast; the lead's ESP-NOW frames to this SoftAP. */
    printf("CAND scen-z8 lead joined=%d\n", scen_z8_wait(&scen_z8_lead_joins, 1, 90));
    printf("CAND scen-z8 other joined=%d\n", scen_z8_wait(&scen_z8_other_joins, 1, 90));
    vTaskDelay(pdMS_TO_TICKS(20000));
    wifi_sta_list_t list = {0};
    Z8_CALL(esp_wifi_ap_get_sta_list(&list), "ap_get_sta_list");
    printf("CANDINFO scen-z8 relay stations=%d\n", list.num);

    /* 4. Downlink to the sleeping lead, as fast as the queue accepts. */
    if (scen_z8_lead_in) {
        uint8_t mac[6];
        esp_wifi_get_mac(WIFI_IF_AP, mac);
        static uint8_t frame[14 + 200];
        memcpy(frame, scen_z8_lead, 6);
        memcpy(frame + 6, mac, 6);
        frame[12] = 0x88;
        frame[13] = 0xb5;
        unsigned sent = 0, refused = 0;
        for (unsigned i = 0; i < 300; i++) {
            if (esp_wifi_internal_tx(WIFI_IF_AP, frame, sizeof frame) == ESP_OK)
                sent++;
            else
                refused++;
        }
        printf("CANDINFO scen-z8 ps downlink sent=%u refused=%u\n", sent, refused);
        vTaskDelay(pdMS_TO_TICKS(5000));
    }

    /* 5. The lead resets without deauthentication about 75 s after joining and rejoins. */
    bool back = scen_z8_wait(&scen_z8_lead_joins, 2, 150);
    printf("CAND scen-z8 lead rejoined after reset=%d\n", back);
    vTaskDelay(pdMS_TO_TICKS(5000));
    printf("CANDINFO scen-z8 lead joins=%u other joins=%u leaves=%u\n", scen_z8_lead_joins, scen_z8_other_joins,
           scen_z8_leaves);
#ifdef C3_MESH_SCENARIO_PQ2
    /* 6. With the stations associated, this board's STA joins the rig's AP on channel 6: the SoftAP follows with a CSA. */
    wifi_sta_list_t before = {0};
    Z8_CALL(esp_wifi_ap_get_sta_list(&before), "csa ap_get_sta_list before");
    printf("CANDINFO scen-z8 csa stations before=%d\n", before.num);
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-z8 csa apsta");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-z8 csa tx power");
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z8 csa tx power readback_qdbm=%d ok=%d\n", power, power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    wifi_config_t sta = {0};
    static const char rig_ssid[] = C3_MESH_SCEN_ROUTER "-h";
    memcpy(sta.sta.ssid, rig_ssid, sizeof rig_ssid - 1);
    memcpy(sta.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    sta.sta.channel = 6;
    sta.sta.failure_retry_cnt = 2;
    sta.sta.pmf_cfg.capable = true;
    Z8_CALL(esp_wifi_set_config(WIFI_IF_STA, &sta), "csa sta config");
    unsigned conn = scen_z8_sta_conn;
    Z8_CALL(esp_wifi_connect(), "csa sta connect");
    bool joined = false;
    for (unsigned i = 0; i < 400 && !joined; i++) {
        joined = scen_z8_sta_conn != conn;
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CAND scen-z8 csa sta joined=%d\n", joined);
    vTaskDelay(pdMS_TO_TICKS(15000));
    uint8_t primary = 0;
    wifi_second_chan_t second;
    esp_wifi_get_channel(&primary, &second);
    wifi_sta_list_t after = {0};
    Z8_CALL(esp_wifi_ap_get_sta_list(&after), "csa ap_get_sta_list after");
    printf("CANDINFO scen-z8 csa channel=%u stations after=%d\n", primary, after.num);
    Z8_CALL(esp_wifi_disconnect(), "csa sta disconnect");
    vTaskDelay(pdMS_TO_TICKS(2000));
#endif
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-z8 back to sta");
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_z8_on_wifi);
    puts("CAND scen-z8 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QS1
#include "esp_netif.h"
#include "esp_private/wifi.h"
// Scenario qs1 (n80 QUEUE-2 S1, coordinator rulings 2026-12-22): the board's own SoftAP on channel 1 with WPA3-SAE and
// PMF required (max 2 stations, default AP netif attached; per-round random SSID C3_MESH_SCEN_ROUTER and passphrase
// C3_MESH_SCEN_PSK) and one of our own C3 stations (wifi-peer C3_PEER_S1, retail image): it joins with SAE, sets
// WIFI_PS_MAX_MODEM (listen interval 10) 10 s after joining, sends nothing, and 45 s after its first join resets
// without deauthentication and rejoins with SAE. Traffic is esp_wifi_internal_tx on WIFI_IF_AP (the z8 precedent):
//   2. a unicast burst to the dozing station until the first refusal;
//   3. right after it, one frame to the broadcast address;
//   4. 3 s later a broadcast burst until the first refusal, then one unicast frame to the station;
//   5. the station's reset and SAE rejoin while the SoftAP still holds its PMF node.
// No A-MSDU sender of any kind. TX capped at C3_MESH_SCEN_TX_DBM and read back. Counts only.
#define QS1_CALL(call, what) printf("CANDINFO scen-qs1 %s err=0x%x\n", what, (unsigned)(call))
static const uint8_t scen_qs1_peer[6] = {C3_SCEN_QR_PEER_BYTES};
static volatile unsigned scen_qs1_joins, scen_qs1_leaves;
static void scen_qs1_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id == WIFI_EVENT_AP_STACONNECTED) {
        const wifi_event_ap_staconnected_t *e = data;
        if (memcmp(e->mac, scen_qs1_peer, 6) == 0)
            scen_qs1_joins++;
    } else if (id == WIFI_EVENT_AP_STADISCONNECTED) {
        const wifi_event_ap_stadisconnected_t *e = data;
        if (memcmp(e->mac, scen_qs1_peer, 6) == 0)
            scen_qs1_leaves++;
    }
}

static bool scen_qs1_wait(volatile unsigned *counter, unsigned at_least, unsigned seconds)
{
    for (unsigned i = 0; i < seconds * 10 && *counter < at_least; i++)
        vTaskDelay(pdMS_TO_TICKS(100));
    return *counter >= at_least;
}

static uint8_t scen_qs1_frame[14 + 200];

/* Frames to DST back to back until the first refusal (at most MAX). Returns the number accepted. */
static unsigned scen_qs1_burst(const uint8_t *dst, unsigned max, esp_err_t *refusal)
{
    memcpy(scen_qs1_frame, dst, 6);
    unsigned accepted = 0;
    *refusal = ESP_OK;
    for (unsigned i = 0; i < max; i++) {
        esp_err_t err = esp_wifi_internal_tx(WIFI_IF_AP, scen_qs1_frame, sizeof scen_qs1_frame);
        if (err != ESP_OK) {
            *refusal = err;
            break;
        }
        accepted++;
    }
    return accepted;
}

static esp_err_t softap_sae_ps_qs1(void)
{
    static const uint8_t bcast[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qs1_on_wifi, NULL), "scen", "events");
    QS1_CALL(esp_netif_init(), "netif init");
    esp_netif_t *netif = esp_netif_create_default_wifi_ap();
    printf("CANDINFO scen-qs1 default ap netif=%d\n", netif != NULL);
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_AP), "scen-qs1 ap mode");
    wifi_config_t ap = {0};
    memcpy(ap.ap.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    ap.ap.ssid_len = sizeof C3_MESH_SCEN_ROUTER - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = WIFI_AUTH_WPA3_PSK;
    ap.ap.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    ap.ap.pmf_cfg.required = true;
    ap.ap.max_connection = 2;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-qs1 softap config");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-qs1 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-qs1 tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_AP, mac);
    memcpy(scen_qs1_frame + 6, mac, 6);
    scen_qs1_frame[12] = 0x88;
    scen_qs1_frame[13] = 0xb5;

    /* 1. The station joins with SAE; it enters power save 10 s later. */
    bool joined = scen_qs1_wait(&scen_qs1_joins, 1, 120);
    printf("CAND scen-qs1 peer joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no station");
    vTaskDelay(pdMS_TO_TICKS(15000));

    /* 2. Unicast to the dozing station until the first refusal; again after 1 s if none (station awake). */
    esp_err_t refusal = ESP_OK;
    unsigned accepted = 0;
    for (unsigned attempt = 0; attempt < 5 && refusal == ESP_OK; attempt++) {
        accepted = scen_qs1_burst(scen_qs1_peer, 400, &refusal);
        printf("CANDINFO scen-qs1 unicast burst %u accepted=%u refusal=0x%x\n", attempt, accepted, (unsigned)refusal);
        if (refusal == ESP_OK)
            vTaskDelay(pdMS_TO_TICKS(1000));
    }
    /* 3. One group frame right after the refusal. */
    memcpy(scen_qs1_frame, bcast, 6);
    QS1_CALL(esp_wifi_internal_tx(WIFI_IF_AP, scen_qs1_frame, sizeof scen_qs1_frame), "group frame after unicast refusal");

    /* 4. The station's queue drains; a broadcast burst to the first refusal, then one unicast frame. */
    vTaskDelay(pdMS_TO_TICKS(3000));
    accepted = scen_qs1_burst(bcast, 400, &refusal);
    printf("CANDINFO scen-qs1 broadcast burst accepted=%u refusal=0x%x\n", accepted, (unsigned)refusal);
    memcpy(scen_qs1_frame, scen_qs1_peer, 6);
    QS1_CALL(esp_wifi_internal_tx(WIFI_IF_AP, scen_qs1_frame, sizeof scen_qs1_frame), "unicast after broadcast refusal");

    /* 5. The station resets without deauthentication about 45 s after joining and rejoins with SAE. */
    bool back = scen_qs1_wait(&scen_qs1_joins, 2, 120);
    printf("CAND scen-qs1 peer rejoined after reset=%d\n", back);
    vTaskDelay(pdMS_TO_TICKS(5000));
    printf("CANDINFO scen-qs1 joins=%u leaves=%u\n", scen_qs1_joins, scen_qs1_leaves);
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-qs1 back to sta");
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qs1_on_wifi);
    puts("CAND scen-qs1 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QS2
// Scenario qs2 (n80 QUEUE-2 S2, coordinator rulings 2026-12-22) on the round-z9 rig, because tools/owe_pair.py's
// two-BSS hostapd does not start on the bench card: our hostapd OWE BSS C3_MESH_SCEN_ROUTER (security_ap owe, BSSID
// 02:43:33:50:52:01, owe_transition_* naming the peer's open BSS) and the peer C3's open BSS C3_MESH_SCEN_ROUTER "-o"
// (wifi-peer C3_PEER_OWE_OPEN; its AP MAC is C3_PEER_STA_MAC) advertising an OWE Transition Mode element that names
// the hostapd BSS. Both on channel 1.
// Manual country channels 1-6; joins name channel 1; scans name channels 1 and 6 and are passive. TX capped at
// C3_MESH_SCEN_TX_DBM and read back. Counts only.
//   1. join the open SSID with owe_enabled, bssid_set to the open BSS;
//   2. join the OWE SSID with owe_enabled, bssid_set to the OWE BSS;
//   3. disconnected, 20 times: a non-blocking passive scan, then 5-40 ms later the same scan again; wait for
//      WIFI_EVENT_SCAN_DONE between pairs.
#define QS2_CALL(call, what) printf("CANDINFO scen-qs2 %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_qs2_conn, scen_qs2_disc, scen_qs2_scans;
static volatile uint8_t scen_qs2_reason;
static void scen_qs2_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base;
    if (id == WIFI_EVENT_STA_CONNECTED) {
        scen_qs2_conn++;
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        scen_qs2_reason = ((const wifi_event_sta_disconnected_t *)data)->reason;
        scen_qs2_disc++;
    }
    else if (id == WIFI_EVENT_SCAN_DONE)
        scen_qs2_scans++;
}

static bool scen_qs2_wait(volatile unsigned *counter, unsigned from, unsigned tenths)
{
    for (unsigned i = 0; i < tenths && *counter == from; i++)
        vTaskDelay(pdMS_TO_TICKS(100));
    return *counter != from;
}

static wifi_auth_mode_t scen_qs2_threshold = WIFI_AUTH_OPEN;
static bool scen_qs2_pmf_required;
static void scen_qs2_join(const char *ssid, size_t len, const uint8_t bssid[6], bool owe, const char *what)
{
    wifi_config_t cfg = {0};
    cfg.sta.threshold.authmode = scen_qs2_threshold;
    memcpy(cfg.sta.ssid, ssid, len);
    cfg.sta.channel = 1;
    cfg.sta.owe_enabled = owe;
    cfg.sta.bssid_set = bssid != NULL;
    if (bssid)
        memcpy(cfg.sta.bssid, bssid, 6);
    cfg.sta.pmf_cfg.capable = true;
    cfg.sta.pmf_cfg.required = scen_qs2_pmf_required;
    cfg.sta.failure_retry_cnt = 1;
    QS2_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), what);
    unsigned conn = scen_qs2_conn;
    QS2_CALL(esp_wifi_connect(), what);
    bool joined = scen_qs2_wait(&scen_qs2_conn, conn, 400);
    wifi_ap_record_t ap = {0};
    esp_err_t info = joined ? esp_wifi_sta_get_ap_info(&ap) : ESP_FAIL;
    printf("CANDINFO scen-qs2 %s joined=%d authmode=%d info=0x%x disconnects=%u last_reason=%u\n", what, joined,
           joined ? (int)ap.authmode : -1, (unsigned)info, scen_qs2_disc, scen_qs2_reason);
    unsigned disc = scen_qs2_disc;
    QS2_CALL(esp_wifi_disconnect(), "disconnect");
    scen_qs2_wait(&scen_qs2_disc, disc, 50);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

static esp_err_t owe_bssid_qs2(void)
{
    static const uint8_t open_bssid[6] = {C3_SCEN_QR_PEER_BYTES};
    static const uint8_t owe_bssid[6] = {0x02, 0x43, 0x33, 0x50, 0x52, 0x01};
    static const char open_ssid[] = C3_MESH_SCEN_ROUTER "-o";
    static const char owe_ssid[] = C3_MESH_SCEN_ROUTER;
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qs2_on_wifi, NULL), "scen", "events");
    wifi_country_t c16 = {.cc = "US", .schan = 1, .nchan = 6, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    SCEN_CHECK(esp_wifi_set_country(&c16), "scen-qs2 country US 1-6 manual");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-qs2 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-qs2 tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");

    /* Diagnosis: a passive scan of channel 1 (hidden BSSes included); only our own two BSSIDs are counted. */
    {
        wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 400, .show_hidden = true};
        esp_err_t serr = esp_wifi_scan_start(&scan, true);
        uint16_t n = 0;
        esp_wifi_scan_get_ap_num(&n);
        wifi_ap_record_t *recs = n ? calloc(n, sizeof *recs) : NULL;
        uint16_t got = n;
        if (recs)
            esp_wifi_scan_get_ap_records(&got, recs);
        for (unsigned w = 0; w < 2; w++) {
            const uint8_t *want = w ? owe_bssid : open_bssid;
            int seen = 0, auth = -1, ch = -1, hidden = -1, pairwise = -1, group = -1;
            for (uint16_t i = 0; recs && i < got; i++)
                if (memcmp(recs[i].bssid, want, 6) == 0) {
                    seen = 1; auth = recs[i].authmode; ch = recs[i].primary; hidden = recs[i].ssid[0] == 0;
                    pairwise = recs[i].pairwise_cipher; group = recs[i].group_cipher;
                }
            printf("CANDINFO scen-qs2 diag scan err=0x%x %s seen=%d authmode=%d channel=%d hidden=%d pairwise=%d group=%d\n",
                   (unsigned)serr, w ? "owe" : "open", seen, auth, ch, hidden, pairwise, group);
        }
        free(recs);
        esp_wifi_clear_ap_list();
    }

    /* Diagnosis controls: the open BSS with OWE off and no bssid_set; the OWE BSS by SSID only. */
    scen_qs2_join(open_ssid, sizeof open_ssid - 1, NULL, false, "join control open no-owe no-bssid");
    scen_qs2_join(owe_ssid, sizeof owe_ssid - 1, NULL, true, "join control owe ssid-only");
    scen_qs2_threshold = WIFI_AUTH_OWE;
    scen_qs2_join(owe_ssid, sizeof owe_ssid - 1, NULL, true, "join control owe ssid-only threshold owe");
    scen_qs2_threshold = WIFI_AUTH_OPEN;

    /* Diagnosis matrix (2026-12-22, coordinator): (a) the OWE SSID with PMF required and threshold OWE, the station
     * config that joined round apim/k4's OWE BSS; (b) the open SSID with OWE on and threshold OPEN (ESP-IDF's documented
     * transition setup), PMF capable; (c) as (b) with PMF required. */
    scen_qs2_pmf_required = true;
    scen_qs2_threshold = WIFI_AUTH_OWE;
    scen_qs2_join(owe_ssid, sizeof owe_ssid - 1, NULL, true, "join matrix a owe pmf-required threshold-owe");
    scen_qs2_threshold = WIFI_AUTH_OPEN;
    scen_qs2_pmf_required = false;
    scen_qs2_join(open_ssid, sizeof open_ssid - 1, NULL, true, "join matrix b open owe threshold-open");
    scen_qs2_pmf_required = true;
    scen_qs2_join(open_ssid, sizeof open_ssid - 1, NULL, true, "join matrix c open owe threshold-open pmf-required");
    scen_qs2_pmf_required = false;

    /* 1 and 2: joins with bssid_set to the open, then the OWE BSS. */
    scen_qs2_join(open_ssid, sizeof open_ssid - 1, open_bssid, true, "join open bssid_set");
    scen_qs2_join(owe_ssid, sizeof owe_ssid - 1, owe_bssid, true, "join owe bssid_set");

    /* 3. Back-to-back passive scan starts, disconnected. */
    wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                               .channel_bitmap.ghz_2_channels = (1u << 1) | (1u << 6)};
    unsigned first_ok = 0, second_ok = 0, done = 0;
    for (unsigned n = 0; n < 20; n++) {
        unsigned scans = scen_qs2_scans;
        first_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(5 + (n * 7) % 36));
        second_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        done += scen_qs2_wait(&scen_qs2_scans, scans, 30);
        vTaskDelay(pdMS_TO_TICKS(500));
        esp_wifi_clear_ap_list();
    }
    printf("CANDINFO scen-qs2 restarts first_ok=%u second_ok=%u done=%u of 20\n", first_ok, second_ok, done);

    /* 3b (redesign 2026-12-22, hidden-BSS rig): disconnected, 20 times: scan start, 0-57 ms, esp_wifi_scan_stop,
     * then an immediate second start (a cancelled scan's channel operation may land after the new start). */
    unsigned stop_ok = 0;
    first_ok = second_ok = done = 0;
    for (unsigned n = 0; n < 20; n++) {
        unsigned scans = scen_qs2_scans;
        first_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS((n * 3) % 58));
        stop_ok += esp_wifi_scan_stop() == ESP_OK;
        second_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        done += scen_qs2_wait(&scen_qs2_scans, scans, 30);
        vTaskDelay(pdMS_TO_TICKS(500));
        esp_wifi_clear_ap_list();
    }
    printf("CANDINFO scen-qs2 stop-restarts first_ok=%u stop_ok=%u second_ok=%u done=%u of 20\n", first_ok, stop_ok,
           second_ok, done);

    /* 3c: joined over OWE through the open SSID (the transition the hidden-BSS rig makes work), 20 pairs of
     * back-to-back passive scan starts 0-38 ms apart (connected scans return to the home channel between channels). */
    scen_qs2_threshold = WIFI_AUTH_OPEN;
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, open_ssid, sizeof open_ssid - 1);
    cfg.sta.channel = 1;
    cfg.sta.owe_enabled = 1;
    cfg.sta.pmf_cfg.capable = true;
    cfg.sta.failure_retry_cnt = 1;
    QS2_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "3c config");
    unsigned conn = scen_qs2_conn;
    QS2_CALL(esp_wifi_connect(), "3c connect");
    bool joined = scen_qs2_wait(&scen_qs2_conn, conn, 400);
    first_ok = second_ok = done = 0;
    for (unsigned n = 0; joined && n < 20; n++) {
        unsigned scans = scen_qs2_scans;
        first_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS((n * 2) % 39));
        second_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        done += scen_qs2_wait(&scen_qs2_scans, scans, 30);
        vTaskDelay(pdMS_TO_TICKS(500));
        esp_wifi_clear_ap_list();
    }
    printf("CANDINFO scen-qs2 connected restarts joined=%d first_ok=%u second_ok=%u done=%u of 20 disconnects=%u\n",
           joined, first_ok, second_ok, done, scen_qs2_disc);
    unsigned disc = scen_qs2_disc;
    QS2_CALL(esp_wifi_disconnect(), "3c disconnect");
    scen_qs2_wait(&scen_qs2_disc, disc, 50);

    /* 3d (2026-12-22): a connect issued while an app scan runs. cnx_sta_connect_cmd cancels the running scan and
     * starts its own at once. 20 times, disconnected: non-blocking passive scan start (channels 1 and 6), 0-57 ms,
     * esp_wifi_connect (open SSID, OWE on, config from 3c), wait for the join, disconnect. */
    unsigned scan_ok = 0, connect_ok = 0, joins = 0;
    for (unsigned n = 0; n < 20; n++) {
        scan_ok += esp_wifi_scan_start(&scan, false) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS((n * 3) % 58));
        conn = scen_qs2_conn;
        connect_ok += esp_wifi_connect() == ESP_OK;
        bool j = scen_qs2_wait(&scen_qs2_conn, conn, 150);
        joins += j;
        disc = scen_qs2_disc;
        esp_wifi_disconnect();
        scen_qs2_wait(&scen_qs2_disc, disc, 50);
        vTaskDelay(pdMS_TO_TICKS(500));
        esp_wifi_clear_ap_list();
    }
    printf("CANDINFO scen-qs2 connect-during-scan scan_ok=%u connect_ok=%u joined=%u of 20 disconnects=%u\n", scan_ok,
           connect_ok, joins, scen_qs2_disc);
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qs2_on_wifi);
    puts("CAND scen-qs2 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QS3
#include "esp_private/wifi.h"
#include "freertos/semphr.h"
// Scenario qs3 (n80 QUEUE-2 S3, coordinator rulings 2026-12-22; built on the ROM-override image): one board joined to
// the rig's own hostapd AP (wpa2-plain, channel 1; per-round random SSID C3_MESH_SCEN_ROUTER and passphrase
// C3_MESH_SCEN_PSK). A normal-priority task streams uplink frames (EtherType 0x88b5 through esp_wifi_internal_tx, the
// z7/z8 precedent) while, five times, the station remains on channel 6 for 200 ms (esp_wifi_remain_on_channel,
// WIFI_ROC_REQ: listen only, nothing is sent there), waits for the done callback and keeps streaming 2 s. Manual
// country channels 1-6. TX capped at C3_MESH_SCEN_TX_DBM and read back. Counts only.
#define QS3_CALL(call, what) printf("CANDINFO scen-qs3 %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_qs3_conn, scen_qs3_disc, scen_qs3_sent, scen_qs3_busy;
static volatile bool scen_qs3_stream;
static SemaphoreHandle_t scen_qs3_done, scen_qs3_roc;
static uint8_t scen_qs3_frame[14 + 36];
static void scen_qs3_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    if (id == WIFI_EVENT_STA_CONNECTED)
        scen_qs3_conn++;
    else if (id == WIFI_EVENT_STA_DISCONNECTED)
        scen_qs3_disc++;
}

static void scen_qs3_roc_done(uint32_t context, uint8_t op_id, wifi_roc_done_status_t status)
{
    (void)context; (void)op_id; (void)status;
    xSemaphoreGive(scen_qs3_roc);
}

static void scen_qs3_streamer(void *arg)
{
    (void)arg;
    while (scen_qs3_stream) {
        if (esp_wifi_internal_tx(WIFI_IF_STA, scen_qs3_frame, sizeof scen_qs3_frame) == ESP_OK)
            scen_qs3_sent++;
        else
            scen_qs3_busy++;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    xSemaphoreGive(scen_qs3_done);
    vTaskDelete(NULL);
}

static esp_err_t roc_stream_qs3(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qs3_on_wifi, NULL), "scen", "events");
    scen_qs3_done = xSemaphoreCreateBinary();
    scen_qs3_roc = xSemaphoreCreateBinary();
    ESP_RETURN_ON_FALSE(scen_qs3_done && scen_qs3_roc, ESP_ERR_NO_MEM, "scen", "semaphores");
    wifi_country_t c16 = {.cc = "US", .schan = 1, .nchan = 6, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    SCEN_CHECK(esp_wifi_set_country(&c16), "scen-qs3 country US 1-6 manual");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-qs3 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-qs3 tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 2;
    QS3_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "sta config");
    unsigned conn = scen_qs3_conn;
    QS3_CALL(esp_wifi_connect(), "connect");
    bool joined = false;
    for (unsigned i = 0; i < 400 && !joined; i++) {
        joined = scen_qs3_conn != conn;
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CAND scen-qs3 joined=%d\n", joined);
    if (joined) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        wifi_ap_record_t ap = {0};
        uint8_t mac[6];
        esp_wifi_sta_get_ap_info(&ap);
        esp_wifi_get_mac(WIFI_IF_STA, mac);
        memcpy(scen_qs3_frame, ap.bssid, 6);
        memcpy(scen_qs3_frame + 6, mac, 6);
        scen_qs3_frame[12] = 0x88;
        scen_qs3_frame[13] = 0xb5;
        scen_qs3_stream = true;
        xTaskCreate(scen_qs3_streamer, "qs3stream", 3072, NULL, tskIDLE_PRIORITY + 2, NULL);
        vTaskDelay(pdMS_TO_TICKS(2000));
        unsigned ok = 0, done = 0;
        for (unsigned n = 0; n < 5; n++) {
            wifi_roc_req_t req = {.ifx = WIFI_IF_STA, .type = WIFI_ROC_REQ, .channel = 6, .sec_channel = WIFI_SECOND_CHAN_NONE,
                                  .wait_time_ms = 200, .done_cb = scen_qs3_roc_done};
            esp_err_t err = esp_wifi_remain_on_channel(&req);
            ok += err == ESP_OK;
            if (err == ESP_OK)
                done += xSemaphoreTake(scen_qs3_roc, pdMS_TO_TICKS(2000)) == pdTRUE;
            printf("CANDINFO scen-qs3 roc %u err=0x%x\n", n, (unsigned)err);
            vTaskDelay(pdMS_TO_TICKS(2000));
        }
        scen_qs3_stream = false;
        xSemaphoreTake(scen_qs3_done, pdMS_TO_TICKS(5000));
        printf("CANDINFO scen-qs3 roc ok=%u done=%u stream sent=%u not_sent=%u\n", ok, done, scen_qs3_sent, scen_qs3_busy);
        unsigned disc = scen_qs3_disc;
        QS3_CALL(esp_wifi_disconnect(), "disconnect");
        for (unsigned i = 0; i < 50 && scen_qs3_disc == disc; i++)
            vTaskDelay(pdMS_TO_TICKS(100));
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qs3_on_wifi);
    puts("CAND scen-qs3 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_QR1
#include "nvs_flash.h"
// Scenario qr1 (n80 QUEUE-2 R1, coordinator ruling 2026-12-22: a reach-only round with ordinary connections only; the
// stack writes every stored record itself, nothing is written to NVS by hand). Rig as scenario qs2: our hostapd OWE BSS
// C3_MESH_SCEN_ROUTER and the peer C3's open BSS C3_MESH_SCEN_ROUTER "-o" (transition element), channel 1.
//   1. NVS flash initialised; Wi-Fi re-initialised with nvs_enable = 1 and WIFI_STORAGE_FLASH; join the open SSID
//      with owe_enabled (the rig is on channel 1; the config sets no channel, see the redesign below) and stay 10 s;
//      disconnect.
//   2. Wi-Fi stopped, deinitialised and initialised again from NVS; connect with the stored configuration; 10 s;
//      disconnect. Twice.
// Redesign (coordinator 2026-12-22, hidden-BSS rig: the OWE BSS hidden with owe_transition lines, see
// security_ap owe_transition): every join leaves the station config's channel at 0 (no channel set), so a connect
// chooses its first scan channel from the station's own stored state; after each re-initialisation the stored config
// is read back, the config is set to the OWE SSID with channel 0 and then back to the stored open-SSID config with
// channel 0 (both esp_wifi_set_config; an update to the same SSID keeps the stored channel), and the board connects.
// Manual country channels 1-6; TX capped at C3_MESH_SCEN_TX_DBM and read back after every start. Counts only. The
// board's flash (NVS included) is restored from its saved image after the round.
#define QR1_CALL(call, what) printf("CANDINFO scen-qr1 %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_qr1_conn, scen_qr1_disc;
static void scen_qr1_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)base; (void)data;
    if (id == WIFI_EVENT_STA_CONNECTED)
        scen_qr1_conn++;
    else if (id == WIFI_EVENT_STA_DISCONNECTED)
        scen_qr1_disc++;
}

static esp_err_t scen_qr1_start(const char *what)
{
    QR1_CALL(esp_wifi_stop(), "stop");
    QR1_CALL(esp_wifi_deinit(), "deinit");
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.nvs_enable = 1;
    SCEN_CHECK(esp_wifi_init(&init), what);
    SCEN_CHECK(esp_wifi_set_storage(WIFI_STORAGE_FLASH), "scen-qr1 storage flash");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-qr1 sta");
    wifi_country_t c16 = {.cc = "US", .schan = 1, .nchan = 6, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    SCEN_CHECK(esp_wifi_set_country(&c16), "scen-qr1 country US 1-6 manual");
    SCEN_CHECK(esp_wifi_start(), "scen-qr1 start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-qr1 %s readback_qdbm=%d ok=%d\n", what, power, power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static void scen_qr1_connect(const char *what)
{
    unsigned conn = scen_qr1_conn;
    QR1_CALL(esp_wifi_connect(), what);
    bool joined = false;
    for (unsigned i = 0; i < 400 && !joined; i++) {
        joined = scen_qr1_conn != conn;
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    wifi_ap_record_t ap = {0};
    printf("CANDINFO scen-qr1 %s joined=%d authmode=%d\n", what, joined,
           joined && esp_wifi_sta_get_ap_info(&ap) == ESP_OK ? (int)ap.authmode : -1);
    vTaskDelay(pdMS_TO_TICKS(10000));
    unsigned disc = scen_qr1_disc;
    QR1_CALL(esp_wifi_disconnect(), "disconnect");
    for (unsigned i = 0; i < 50 && scen_qr1_disc == disc; i++)
        vTaskDelay(pdMS_TO_TICKS(100));
    vTaskDelay(pdMS_TO_TICKS(1000));
}

static esp_err_t stored_records_qr1(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qr1_on_wifi, NULL), "scen", "events");
    esp_err_t nvs = nvs_flash_init();
    printf("CAND scen-qr1 nvs_flash_init err=0x%x\n", (unsigned)nvs);
    ESP_RETURN_ON_ERROR(nvs, "scen", "nvs");
    ESP_RETURN_ON_ERROR(scen_qr1_start("init nvs"), "scen", "init 1");
    static const char open_ssid[] = C3_MESH_SCEN_ROUTER "-o";
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, open_ssid, sizeof open_ssid - 1);
    cfg.sta.channel = 0;
    cfg.sta.owe_enabled = 1;
    cfg.sta.pmf_cfg.capable = true;
    cfg.sta.failure_retry_cnt = 1;
    QR1_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "config open owe");
    scen_qr1_connect("join 1");
    for (unsigned n = 0; n < 2; n++) {
        ESP_RETURN_ON_ERROR(scen_qr1_start("reinit from nvs"), "scen", "reinit");
        wifi_config_t stored = {0};
        QR1_CALL(esp_wifi_get_config(WIFI_IF_STA, &stored), "get stored config");
        printf("CANDINFO scen-qr1 stored owe=%d channel=%u\n", stored.sta.owe_enabled, stored.sta.channel);
        /* The stored config with channel 0, set by way of the other SSID (an update to the same SSID keeps the
         * stored channel). */
        wifi_config_t other = stored;
        static const char owe_ssid[] = C3_MESH_SCEN_ROUTER;
        memset(other.sta.ssid, 0, sizeof other.sta.ssid);
        memcpy(other.sta.ssid, owe_ssid, sizeof owe_ssid - 1);
        other.sta.channel = 0;
        QR1_CALL(esp_wifi_set_config(WIFI_IF_STA, &other), "config other ssid channel 0");
        stored.sta.channel = 0;
        QR1_CALL(esp_wifi_set_config(WIFI_IF_STA, &stored), "config stored ssid channel 0");
        scen_qr1_connect(n ? "join 3 stored" : "join 2 stored");
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_qr1_on_wifi);
    puts("CAND scen-qr1 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Z9
// Scenario z9 (n80-triage Q4, coordinator-approved 2026-12-21): OWE transition from two of our own devices. The rig's
// hostapd runs an OWE BSS on channel 1 (security_ap owe, SSID C3_MESH_SCEN_ROUTER, owe_transition_* naming the
// peer's open BSS); the peer C3 (wifi-peer C3_PEER_OWE_OPEN) runs the open BSS C3_MESH_SCEN_ROUTER "-o" on channel 1,
// advertising a standard OWE Transition Mode element that names the hostapd BSS. This board, with OWE enabled,
// scans channel 1 passively and joins the open SSID twice. TX capped at C3_MESH_SCEN_TX_DBM and read back. Counts only.
#define Z9_CALL(call, what) printf("CANDINFO scen-z9 %s err=0x%x\n", what, (unsigned)(call))
static esp_err_t owe_transition_z9(void)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-z9 tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-z9 tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    wifi_scan_config_t scan = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 300};
    Z9_CALL(esp_wifi_scan_start(&scan, true), "scan passive ch1");
    uint16_t found = 0;
    esp_wifi_scan_get_ap_num(&found);
    printf("CANDINFO scen-z9 scan count=%u\n", (unsigned)found);
    /* Our own two BSSes only (the round's SSID prefix): authmode and channel, nothing else is printed. */
    static wifi_ap_record_t recs[16];
    uint16_t nrec = 16;
    if (esp_wifi_scan_get_ap_records(&nrec, recs) == ESP_OK) {
        for (unsigned i = 0; i < nrec; i++) {
            if (strncmp((const char *)recs[i].ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1) == 0)
                printf("CANDINFO scen-z9 own bss open=%d authmode=%d channel=%u\n",
                       recs[i].ssid[sizeof C3_MESH_SCEN_ROUTER - 1] == '-', recs[i].authmode, recs[i].primary);
        }
    }
    esp_wifi_clear_ap_list();
    static const char open_ssid[] = C3_MESH_SCEN_ROUTER "-o";
    for (int n = 0; n < 3; n++) {  /* 0: plain open join (control); 1, 2: OWE enabled */
        wifi_config_t cfg = {0};
        memcpy(cfg.sta.ssid, open_ssid, sizeof open_ssid - 1);
        cfg.sta.channel = 1;
        cfg.sta.owe_enabled = n > 0;
        cfg.sta.threshold.authmode = WIFI_AUTH_OPEN;
        cfg.sta.failure_retry_cnt = 2;
        Z9_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "config open ssid owe");
        unsigned conn = scen_i_conn;
        Z9_CALL(esp_wifi_connect(), "connect");
        bool joined = scen_i_wait(&scen_i_conn, conn, 40);
        wifi_ap_record_t ap = {0};
        esp_err_t info = esp_wifi_sta_get_ap_info(&ap);
        printf("CAND scen-z9 join %d joined=%d info=0x%x authmode=%d\n", n, joined, (unsigned)info, ap.authmode);
        vTaskDelay(pdMS_TO_TICKS(5000));
        unsigned disc = scen_i_disc;
        Z9_CALL(esp_wifi_disconnect(), "disconnect");
        scen_i_wait(&scen_i_disc, disc, 10);
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO scen-z9 connects=%u disconnects=%u\n", scen_i_conn, scen_i_disc);
    puts("CAND scen-z9 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_Y
#include "esp_now.h"
// Scenario y (coordinator-approved 2026-12-20, board queue item 3): more public-API variants with the rig's own
// NetworkManager AP (as scenario p: channel 1, BSSID 02:43:33:50:52:01, per-round random C3_MESH_SCEN_ROUTER /
// _PSK, TX capped at C3_MESH_SCEN_TX_DBM and read back). Steps: statistics dump; country code with 802.11d;
// default scan parameters; a scan for the AP's BSSID; vendor IEs in probe and association requests with an
// active scan and a join; max-modem PS with a listen interval; the LR protocol bit on the STA; ESP-NOW unicast
// to the AP's BSSID; APSTA with a beacon vendor IE, the LR bit on the SoftAP and an encrypted ESP-NOW peer on
// the AP interface; fast reconnect (scan, BSSID+channel set, connect, disconnect, connect, disconnect), then the
// AP goes away ("CANDHOST ap-down") before a last connect (auth timeout) and comes back. Counts only.
static const uint8_t scen_y_bssid[6] = {0x02, 0x43, 0x33, 0x50, 0x52, 0x01};
#define Y_CALL(call, what) printf("CANDINFO scen-y %s err=0x%x\n", what, (unsigned)(call))

static esp_err_t scen_y_cap(const char *what)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-y %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static bool scen_y_join(wifi_config_t *cfg, const char *what)
{
    Y_CALL(esp_wifi_set_config(WIFI_IF_STA, cfg), what);
    unsigned conn = scen_i_conn;
    Y_CALL(esp_wifi_connect(), what);
    bool joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-y %s joined=%d\n", what, joined);
    return joined;
}

static void scen_y_leave(void)
{
    unsigned disc = scen_i_disc;
    Y_CALL(esp_wifi_disconnect(), "disconnect");
    scen_i_wait(&scen_i_disc, disc, 10);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

static esp_err_t api_variants_y(void)
{
    ESP_RETURN_ON_ERROR(scen_y_cap("tx power"), "scen", "cap");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 1;
    cfg.sta.failure_retry_cnt = 1;

    /* 1-3. Statistics, country code with 802.11d, default scan parameters. */
    Y_CALL(esp_wifi_statis_dump(WIFI_STATIS_RXTX), "statis_dump rxtx");
    Y_CALL(esp_wifi_set_country_code("US", true), "set_country_code US 11d");
    wifi_scan_default_params_t params = {.scan_time.active = {.min = 30, .max = 80}, .scan_time.passive = 110,
                                         .home_chan_dwell_time = 40};
    Y_CALL(esp_wifi_set_scan_parameters(&params), "set_scan_parameters");

    /* 4. A scan for the AP's BSSID on channel 1. */
    wifi_scan_config_t scan = {.bssid = (uint8_t *)scen_y_bssid, .channel = 1, .scan_type = WIFI_SCAN_TYPE_ACTIVE};
    Y_CALL(esp_wifi_scan_start(&scan, true), "scan bssid");
    uint16_t found = 0;
    esp_wifi_scan_get_ap_num(&found);
    printf("CANDINFO scen-y bssid scan count=%u\n", (unsigned)found);
    esp_wifi_clear_ap_list();

    /* 5. Vendor IEs in probe and association requests, an active scan, then a join. */
    static const uint8_t vnd[] = {WIFI_VENDOR_IE_ELEMENT_ID, 6, 0x02, 0x43, 0x33, 0x01, 0xc3, 0x01};
    Y_CALL(esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_PROBE_REQ, WIFI_VND_IE_ID_0, vnd), "vendor ie probe req");
    Y_CALL(esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_ASSOC_REQ, WIFI_VND_IE_ID_0, vnd), "vendor ie assoc req");
    wifi_scan_config_t active = {.channel = 1, .scan_type = WIFI_SCAN_TYPE_ACTIVE};
    Y_CALL(esp_wifi_scan_start(&active, true), "scan active vendor ie");
    esp_wifi_clear_ap_list();
    if (scen_y_join(&cfg, "join vendor ie")) {
        Y_CALL(esp_wifi_statis_dump(WIFI_STATIS_RXTX), "statis_dump rxtx connected");
        scen_y_leave();
    }
    Y_CALL(esp_wifi_set_vendor_ie(false, WIFI_VND_IE_TYPE_PROBE_REQ, WIFI_VND_IE_ID_0, NULL), "vendor ie probe req off");
    Y_CALL(esp_wifi_set_vendor_ie(false, WIFI_VND_IE_TYPE_ASSOC_REQ, WIFI_VND_IE_ID_0, NULL), "vendor ie assoc req off");

    /* 6. Max-modem PS with a listen interval of 3. */
    Y_CALL(esp_wifi_set_ps(WIFI_PS_MAX_MODEM), "set_ps max modem");
    cfg.sta.listen_interval = 3;
    if (scen_y_join(&cfg, "join max modem")) {
        vTaskDelay(pdMS_TO_TICKS(10000));
        scen_y_leave();
    }
    cfg.sta.listen_interval = 0;
    Y_CALL(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "set_ps min modem");

    /* 7. The LR bit on the STA (with b/g/n), a join; ESP-NOW unicast to the AP's BSSID. */
    Y_CALL(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR),
           "set_protocol sta bgn+lr");
    if (scen_y_join(&cfg, "join lr bit")) {
        Y_CALL(esp_now_init(), "espnow init");
        esp_now_peer_info_t peer = {0};
        memcpy(peer.peer_addr, scen_y_bssid, 6);
        peer.ifidx = WIFI_IF_STA;
        Y_CALL(esp_now_add_peer(&peer), "espnow add ap peer");
        static const uint8_t body[] = "c3-scen-y-espnow";
        unsigned ok = 0;
        for (int i = 0; i < 5; i++) {
            ok += esp_now_send(scen_y_bssid, body, sizeof body) == ESP_OK;
            vTaskDelay(pdMS_TO_TICKS(200));
        }
        printf("CANDINFO scen-y espnow sent=%u\n", ok);
        esp_now_deinit();
        scen_y_leave();
    }
    Y_CALL(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N), "set_protocol sta bgn");

    /* 8. APSTA: a beacon vendor IE, the LR bit on the SoftAP, an encrypted ESP-NOW peer on the AP interface. */
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-y apsta");
    wifi_config_t ap = {0};
    static const char ap_ssid[] = C3_MESH_SCEN_ROUTER "-y";
    memcpy(ap.ap.ssid, ap_ssid, sizeof ap_ssid - 1);
    ap.ap.ssid_len = sizeof ap_ssid - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 1;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.max_connection = 1;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-y ap config");
    ESP_RETURN_ON_ERROR(scen_y_cap("tx power apsta"), "scen", "cap");
    Y_CALL(esp_wifi_set_vendor_ie(true, WIFI_VND_IE_TYPE_BEACON, WIFI_VND_IE_ID_0, vnd), "vendor ie beacon");
    Y_CALL(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR),
           "set_protocol ap bgn+lr");
    vTaskDelay(pdMS_TO_TICKS(3000));
    Y_CALL(esp_now_init(), "espnow init ap");
    _Static_assert(sizeof C3_MESH_SCEN_PSK - 1 >= 32, "scenario y needs a 32-character C3_MESH_SCEN_PSK (PMK and LMK)");
    Y_CALL(esp_now_set_pmk((const uint8_t *)C3_MESH_SCEN_PSK + 16), "espnow pmk");
    esp_now_peer_info_t apeer = {0};
    memcpy(apeer.peer_addr, scen_y_bssid, 6);
    apeer.ifidx = WIFI_IF_AP;
    apeer.encrypt = true;
    memcpy(apeer.lmk, C3_MESH_SCEN_PSK, 16);
    Y_CALL(esp_now_add_peer(&apeer), "espnow add encrypted peer on ap ifidx");
    static const uint8_t ebody[] = "c3-scen-y-encnow";
    Y_CALL(esp_now_send(scen_y_bssid, ebody, sizeof ebody), "espnow send encrypted ap ifidx");
    vTaskDelay(pdMS_TO_TICKS(500));
    esp_now_deinit();
    scen_y_join(&cfg, "join apsta");
    vTaskDelay(pdMS_TO_TICKS(3000));
    scen_y_leave();
    Y_CALL(esp_wifi_set_vendor_ie(false, WIFI_VND_IE_TYPE_BEACON, WIFI_VND_IE_ID_0, NULL), "vendor ie beacon off");
    Y_CALL(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N), "set_protocol ap bgn");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-y back to sta");

    /* 9. Fast reconnect, then the auth timeout with the AP gone. */
    wifi_scan_config_t s1 = {.channel = 1};
    Y_CALL(esp_wifi_scan_start(&s1, true), "scan before fast reconnect");
    esp_wifi_clear_ap_list();
    cfg.sta.bssid_set = true;
    memcpy(cfg.sta.bssid, scen_y_bssid, 6);
    if (scen_y_join(&cfg, "fast connect 1")) {
        scen_y_leave();
    }
    if (scen_y_join(&cfg, "fast connect 2")) {
        scen_y_leave();
    }
    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    scen_i_host("ap-down", mac);
    vTaskDelay(pdMS_TO_TICKS(4000));
    unsigned disc = scen_i_disc;
    Y_CALL(esp_wifi_connect(), "connect ap gone");
    printf("CANDINFO scen-y ap-gone disconnected=%d\n", scen_i_wait(&scen_i_disc, disc, 40));
    scen_i_host("ap-up", mac);
    vTaskDelay(pdMS_TO_TICKS(8000));

    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    printf("CANDINFO scen-y connects=%u disconnects=%u\n", scen_i_conn, scen_i_disc);
    puts("CAND scen-y sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_P
// Scenario p (coordinator-approved 2026-12-20, libnet80211 group G): ordinary public-API variants that
// earlier rounds did not take, with the rig's own NetworkManager AP (as scenario i: channel 1, BSSID
// 02:43:33:50:52:01, per-round random C3_MESH_SCEN_ROUTER/_PSK, TX capped). Steps: band mode and band set
// to 2.4 GHz; the STA protocol changed while started; a join with the AP's BSSID and channel fixed (no
// scan) and the negotiated PHY mode read; a passive scan of channels 1 and 6 while connected with a
// home-channel dwell; then APSTA with the board's own SoftAP started on channel 6 and the station joining
// the AP on channel 1, so the SoftAP follows to channel 1 (channel switch announcement).
static const uint8_t scen_p_bssid[6] = {0x02, 0x43, 0x33, 0x50, 0x52, 0x01};
static esp_err_t scen_p_cap(const char *what)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-p %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static esp_err_t api_variants_p(void)
{
    ESP_RETURN_ON_ERROR(scen_p_cap("tx power"), "scen", "cap");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");

    /* 1. Band mode and band, both 2.4 GHz (the only band the C3 has). */
    H_CALL(esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY), "set_band_mode 2g");
    H_CALL(esp_wifi_set_band(WIFI_BAND_2G), "set_band 2g");

    /* 2. The STA protocol changed while started, then restored. */
    H_CALL(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G), "set_protocol bg");
    H_CALL(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N), "set_protocol bgn");

    /* 3. Join with BSSID and channel fixed, read the negotiated PHY mode. */
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 1;
    cfg.sta.bssid_set = true;
    memcpy(cfg.sta.bssid, scen_p_bssid, 6);
    cfg.sta.failure_retry_cnt = 1;
    H_CALL(esp_wifi_set_config(WIFI_IF_STA, &cfg), "config bssid+channel");
    unsigned conn = scen_i_conn;
    H_CALL(esp_wifi_connect(), "connect bssid+channel");
    bool joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-p joined=%d\n", joined);
    if (joined) {
        wifi_phy_mode_t mode = 0;
        H_CALL(esp_wifi_sta_get_negotiated_phymode(&mode), "negotiated phymode");
        vTaskDelay(pdMS_TO_TICKS(2000));
        /* 4. Passive scan of channels 1 and 6 while connected, with a home-channel dwell. */
        wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                                   .home_chan_dwell_time = 50,
                                   .channel_bitmap.ghz_2_channels = (1u << 1) | (1u << 6)};
        H_CALL(esp_wifi_scan_start(&scan, true), "scan passive ch1+6 connected dwell");
        uint16_t found = 0;
        esp_wifi_scan_get_ap_num(&found);
        printf("CANDINFO scen-p connected scan count=%u\n", (unsigned)found);
        H_CALL(esp_wifi_clear_ap_list(), "clear_ap_list");
        H_CALL(esp_wifi_disconnect(), "disconnect");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }

    /* 5. APSTA: the board's SoftAP on channel 6, then the station joins the AP on channel 1. */
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-p apsta");
    wifi_config_t ap = {0};
    static const char ap_ssid[] = C3_MESH_SCEN_ROUTER "-s";
    memcpy(ap.ap.ssid, ap_ssid, sizeof ap_ssid - 1);
    ap.ap.ssid_len = sizeof ap_ssid - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = 6;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.max_connection = 1;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap), "scen-p ap config ch6");
    ESP_RETURN_ON_ERROR(scen_p_cap("tx power apsta"), "scen", "cap");
    vTaskDelay(pdMS_TO_TICKS(3000));
    conn = scen_i_conn;
    H_CALL(esp_wifi_connect(), "connect apsta");
    joined = scen_i_wait(&scen_i_conn, conn, 30);
    printf("CAND scen-p apsta joined=%d\n", joined);
    vTaskDelay(pdMS_TO_TICKS(5000));
    uint8_t primary = 0;
    wifi_second_chan_t second = 0;
    esp_wifi_get_channel(&primary, &second);
    printf("CANDINFO scen-p apsta channel=%u\n", (unsigned)primary);
    H_CALL(esp_wifi_disconnect(), "disconnect apsta");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-p back to sta");

    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
    puts("CAND scen-p sweep done");
    return ESP_OK;
}
#endif

#if defined(C3_MESH_SCENARIO_Q) || defined(C3_MESH_SCENARIO_R) || defined(C3_MESH_SCENARIO_S)
#include "esp_now.h"
// Scenarios q (receiver, the measured board) and r (sender, the peer board), coordinator-approved
// 2026-12-20, libnet80211 item E: encrypted unicast ESP-NOW between our two boards only, on channel 1.
// Both boards run as unconnected stations on channel 1 with TX capped at C3_MESH_SCEN_TX_DBM; each adds
// the other (C3_SCEN_QR_PEER_BYTES, from C3_PEER_STA_MAC) as an encrypted peer. The PMK is the first 16
// and the LMK the last 16 characters of C3_MESH_SCEN_PSK (per-round random, never committed). The
// sender sends a 32-byte frame to the receiver every 500 ms for SCEN_R_SECONDS; the receiver counts
// frames for 30 s. Only counts are printed.
// Scenario s (round q2, coordinator-approved 2026-12-20) is the receiver q after first joining the rig's
// own hostapd AP (security_ap profile wpa3-sae: SAE, PMF required; channel 1; SSID C3_MESH_SCEN_ROUTER,
// passphrase C3_MESH_SCEN_PSK): a station associated with PMF takes a different receive path for
// protected action frames (sta_recv_mgmt).
#ifndef C3_SCEN_QR_PEER_BYTES
#error "scenarios q and r need C3_PEER_STA_MAC (the other board's station MAC)"
#endif
#define SCEN_R_SECONDS 900
static const uint8_t scen_qr_peer[6] = {C3_SCEN_QR_PEER_BYTES};
static volatile unsigned scen_q_frames;
static void scen_q_recv(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    (void)data;
    (void)len;
    if (memcmp(info->src_addr, scen_qr_peer, 6) == 0)
        scen_q_frames++;
}

static esp_err_t espnow_encrypted_qr(void)
{
#if defined(C3_MESH_SCENARIO_Q)
    const char *tag = "scen-q";
#elif defined(C3_MESH_SCENARIO_S)
    const char *tag = "scen-s";
#else
    const char *tag = "scen-r";
#endif
    _Static_assert(sizeof C3_MESH_SCEN_PSK - 1 >= 32, "C3_MESH_SCEN_PSK needs 32 characters for PMK and LMK");
#ifdef C3_MESH_SCENARIO_S
    /* Join the rig's WPA3/PMF AP on channel 1 first. */
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi, NULL), "scen", "events");
    wifi_config_t sta = {0};
    memcpy(sta.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(sta.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    sta.sta.channel = 1;
    sta.sta.threshold.authmode = WIFI_AUTH_WPA3_PSK;
    sta.sta.pmf_cfg.capable = true;
    sta.sta.pmf_cfg.required = true;
    sta.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    sta.sta.failure_retry_cnt = 1;
    SCEN_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta), "scen-s sta config");
    unsigned conn = scen_i_conn;
    SCEN_CHECK(esp_wifi_connect(), "scen-s connect");
    bool joined = scen_i_wait(&scen_i_conn, conn, 40);
    printf("CAND scen-s joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "PMF AP join failed");
#else
    SCEN_CHECK(esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE), "scen-qr channel 1");
#endif
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-qr tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND %s tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", tag, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    SCEN_CHECK(esp_now_init(), "scen-qr espnow init");
    SCEN_CHECK(esp_now_set_pmk((const uint8_t *)C3_MESH_SCEN_PSK), "scen-qr pmk");
    esp_now_peer_info_t peer = {0};
    memcpy(peer.peer_addr, scen_qr_peer, 6);
    memcpy(peer.lmk, C3_MESH_SCEN_PSK + sizeof C3_MESH_SCEN_PSK - 1 - 16, 16);
    peer.channel = 1;
    peer.ifidx = WIFI_IF_STA;
    peer.encrypt = true;
    SCEN_CHECK(esp_now_add_peer(&peer), "scen-qr add encrypted peer");
#if defined(C3_MESH_SCENARIO_Q) || defined(C3_MESH_SCENARIO_S)
    SCEN_CHECK(esp_now_register_recv_cb(scen_q_recv), "scen-q recv cb");
    vTaskDelay(pdMS_TO_TICKS(30000));
    printf("CANDINFO %s frames=%u\n", tag, scen_q_frames);
    printf("CAND %s received=%d\n", tag, scen_q_frames > 0);
#else
    static const uint8_t payload[32] = "c3-espnow-encrypted-round-q-r";
    unsigned ok = 0;
    for (unsigned i = 0; i < SCEN_R_SECONDS * 2; i++) {
        ok += esp_now_send(scen_qr_peer, payload, sizeof payload) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(500));
    }
    printf("CANDINFO scen-r sent=%u\n", ok);
#endif
    esp_now_deinit();
#ifdef C3_MESH_SCENARIO_S
    esp_wifi_disconnect();
    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_i_on_wifi);
#endif
    printf("CAND %s sweep done\n", tag);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_U
// Scenario u (round F2, coordinator-approved 2026-12-20): this board is the child of the peer's fixed root
// (targets/esp32c3/wifi-peer, C3_PEER_MESH_ROOT). It asks the root ("c3m switch 6", then "c3m switch 1")
// to move the mesh with a channel switch announcement; the child follows. Channels 1 and 6 only.
static esp_err_t mesh_scenario_u(void)
{
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-u parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(2000));
    static const int chans[2] = {6, 1};
    for (int i = 0; i < 2; i++) {
        char text[24];
        snprintf(text, sizeof text, "c3m switch %d", chans[i]);
        printf("CAND scen-u ask switch %d err=0x%x\n", chans[i], (unsigned)scen_send_root(text));
        uint8_t primary = 0;
        wifi_second_chan_t second = 0;
        for (int t = 0; t < 300 && primary != chans[i]; t++) {
            vTaskDelay(pdMS_TO_TICKS(100));
            esp_wifi_get_channel(&primary, &second);
        }
        printf("CANDINFO scen-u channel now=%u want=%d parent=%d\n", (unsigned)primary, chans[i], scen_parent);
        vTaskDelay(pdMS_TO_TICKS(5000));
    }
    return ESP_OK;
}
#endif

#if defined(C3_MESH_SCENARIO_M1) || defined(C3_MESH_SCENARIO_M2) || defined(C3_MESH_SCENARIO_M3) || defined(C3_MESH_SCENARIO_M4)
// Scenarios m1-m4 (n80-triage Q3, coordinator-approved 2026-12-21; apif follow-ups). Two of our own C3 boards on
// channel 1, TX capped and read back; per-round random mesh ID, mesh-AP password and router SSID. Sends are
// non-blocking with the default TOS (the g/v lesson under mesh PS). Counts only.
//   m1: this board is the fixed root with mesh PS; the peer child (C3_PEER_MESH_PS) requests duty 25; the root asks
//       it three times to signal its duty ("c3m duty 3": esp_mesh_ps_duty_signaling(3)).
//   m2: the peer is the fixed root with mesh PS (C3_PEER_MESH_ROOT, C3_PEER_MESH_PS); this board joins as its child
//       without mesh PS and exchanges pings for a minute.
//   m3: self-organised pair with the rig's hostapd router (as x); once this board is the root (it asks the peer to
//       waive if the peer was elected), it fixes the root, waits 20 s, and releases it.
//   m4: this board is the child of the peer's fixed root, with the router BSSID in the mesh config; it sends a
//       non-blocking packet to the root every 50 ms while the root resets ("c3m leave hard"), then rejoins.
static esp_err_t scen_m_send(const mesh_addr_t *to, const char *text)
{
    mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_DEF};
    return esp_mesh_send(to, &data, MESH_DATA_P2P | MESH_DATA_NONBLOCK, NULL, 0);
}
#endif

#ifdef C3_MESH_SCENARIO_M1
static esp_err_t mesh_scenario_m1(void)
{
    bool joined = scen_wait(&scen_child, true, 900);
    printf("CAND scen-m1 child joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no child");
    mesh_addr_t child;
    memcpy(child.addr, scen_child_mac, 6);
    for (int round = 0; round < 3; round++) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        printf("CAND scen-m1 ask duty signaling err=0x%x\n", (unsigned)scen_m_send(&child, "c3m duty 3"));
        vTaskDelay(pdMS_TO_TICKS(10000));
        printf("CANDINFO scen-m1 round=%d child=%d running=%d\n", round, scen_child, esp_mesh_get_running_active_duty_cycle());
    }
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_M2
static esp_err_t mesh_scenario_m2(void)
{
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-m2 parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    unsigned sent = 0;
    for (int n = 0; n < 12; n++) {
        char text[24];
        snprintf(text, sizeof text, "c3m ping %d", n);
        sent += scen_m_send(NULL, text) == ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(5000));
    }
    printf("CANDINFO scen-m2 sent=%u parent=%d\n", sent, scen_parent);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_M3
static bool scen_m3_formed(void)
{
    return (esp_mesh_is_root() && scen_child) || (!esp_mesh_is_root() && scen_parent);
}

static esp_err_t mesh_scenario_m3(void)
{
    printf("CAND scen-m3 self organized err=0x%x\n", (unsigned)esp_mesh_set_self_organized(true, true));
    printf("CAND scen-m3 allow conflicts err=0x%x\n", (unsigned)esp_mesh_allow_root_conflicts(true));
    bool formed = false;
    for (int t = 0; t < 1800 && !formed; t++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        formed = scen_m3_formed();
    }
    vTaskDelay(pdMS_TO_TICKS(3000));
    printf("CAND scen-m3 formed=%d root=%d\n", formed, esp_mesh_is_root());
    ESP_RETURN_ON_FALSE(formed, ESP_FAIL, "scen", "no two-node mesh");
    if (!esp_mesh_is_root()) {
        printf("CAND scen-m3 ask waive err=0x%x\n", (unsigned)scen_send_root("c3m waive"));  /* no PS: blocking P2P, as x */
        for (int t = 0; t < 600 && !(esp_mesh_is_root() && scen_child); t++)
            vTaskDelay(pdMS_TO_TICKS(100));
    }
    printf("CAND scen-m3 root now=%d\n", esp_mesh_is_root());
    if (esp_mesh_is_root()) {
        printf("CAND scen-m3 fix root err=0x%x\n", (unsigned)esp_mesh_fix_root(true));
        vTaskDelay(pdMS_TO_TICKS(20000));
        printf("CAND scen-m3 release root err=0x%x\n", (unsigned)esp_mesh_fix_root(false));
        vTaskDelay(pdMS_TO_TICKS(10000));
    }
    printf("CANDINFO scen-m3 end root=%d child=%d parent=%d\n", esp_mesh_is_root(), scen_child, scen_parent);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_M4
static esp_err_t mesh_scenario_m4(void)
{
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-m4 parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(3000));
    printf("CAND scen-m4 ask root reset err=0x%x\n", (unsigned)scen_send_root("c3m leave hard"));  /* no PS: blocking P2P */
    unsigned ok = 0, failed = 0;
    for (int n = 0; n < 400; n++) {  /* 20 s of non-blocking sends every 50 ms across the root's reset */
        if (scen_m_send(NULL, "c3m stream") == ESP_OK)
            ok++;
        else
            failed++;
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    printf("CANDINFO scen-m4 stream ok=%u failed=%u\n", ok, failed);
    bool back = scen_wait(&scen_parent, true, 1200);
    printf("CAND scen-m4 rejoined=%d losses=%u\n", back, scen_parent_losses);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_X
// Scenario x (round F1 redesign, coordinator-approved 2026-12-20): two self-organised nodes, no fixed root,
// root conflicts allowed. The router is the rig's own hostapd WPA2 AP on channel 1 (SSID C3_MESH_SCEN_ROUTER,
// passphrase C3_MESH_SCEN_PSK, per-round random), so the nodes elect a root by router RSSI. Then the root
// hands its role over: this board waives if it is the root, or asks the peer root to ("c3m waive"). Finally,
// as a non-root, it disconnects and reconnects to its known parent (esp_mesh_disconnect/esp_mesh_connect).
// Channel 1 only; counts only.
static void scen_x_events(const char *when)
{
    printf("CANDINFO scen-x %s root=%d layer=%d parent=%d child=%d total=%d events", when, esp_mesh_is_root(),
           esp_mesh_get_layer(), scen_parent, scen_child, esp_mesh_get_total_node_num());
    for (int i = 0; i < 48; i++) {
        if (scen_event_count[i]) {
            printf(" %d:%u", i, scen_event_count[i]);
        }
    }
    printf("\n");
}

static bool scen_x_formed(void)
{
    return (esp_mesh_is_root() && scen_child) || (!esp_mesh_is_root() && scen_parent);
}

static esp_err_t mesh_scenario_x(void)
{
    printf("CAND scen-x self organized err=0x%x\n", (unsigned)esp_mesh_set_self_organized(true, true));
    printf("CAND scen-x allow conflicts err=0x%x\n", (unsigned)esp_mesh_allow_root_conflicts(true));
    bool formed = false;
    for (int t = 0; t < 1800 && !formed; t++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        formed = scen_x_formed();
    }
    vTaskDelay(pdMS_TO_TICKS(3000));
    printf("CAND scen-x formed=%d\n", formed);
    scen_x_events("elected");
    ESP_RETURN_ON_FALSE(formed, ESP_FAIL, "scen", "no two-node mesh");
    if (esp_mesh_is_root()) {
        mesh_vote_t vote = {.percentage = 0.9f, .is_rc_specified = false, .config = {.attempts = 15}};
        printf("CAND scen-x waive (root) err=0x%x\n", (unsigned)esp_mesh_waive_root(&vote, MESH_VOTE_REASON_ROOT_INITIATED));
    } else {
        printf("CAND scen-x ask waive err=0x%x\n", (unsigned)scen_send_root("c3m waive"));
    }
    for (int t = 0; t < 600; t++) {  /* up to 60 s for the vote and the new topology */
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    scen_x_events("after waive");
    for (int t = 0; t < 600 && !scen_x_formed(); t++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    if (!esp_mesh_is_root() && scen_parent) {
        printf("CAND scen-x disconnect err=0x%x\n", (unsigned)esp_mesh_disconnect());
        vTaskDelay(pdMS_TO_TICKS(3000));
        printf("CAND scen-x connect err=0x%x\n", (unsigned)esp_mesh_connect());
        bool back = scen_wait(&scen_parent, true, 900);
        printf("CANDINFO scen-x reconnected=%d\n", back);
    } else {
        printf("CANDINFO scen-x reconnect skipped root=%d parent=%d\n", esp_mesh_is_root(), scen_parent);
    }
    scen_x_events("end");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_W
#include "esp_mesh_internal.h"
// Scenario w (coordinator-approved 2026-12-20, "a + root channel switch"): this board is the fixed root
// (as in a) and the peer its child, built with C3_PEER_MESH_FOLLOW (allow_channel_switch) so it follows.
// The root sets a 1000 ms mesh beacon interval, exchanges data, then moves the mesh 1 -> 6 -> 1 with
// esp_mesh_switch_channel (5 announcement beacons) and exchanges data after each move. Channels 1 and 6 only.
static esp_err_t mesh_scenario_w(void)
{
    printf("CAND scen-w beacon interval err=0x%x\n", (unsigned)esp_mesh_set_beacon_interval(1000));
    int interval = -1;
    printf("CANDINFO scen-w beacon interval get err=0x%x value=%d\n", (unsigned)esp_mesh_get_beacon_interval(&interval),
           interval);
    bool joined = scen_wait(&scen_child, true, 900);
    printf("CAND scen-w child joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no child");
    scen_expect("c3m up", 100);
    unsigned pongs = scen_pings(0, 3);
    printf("CANDINFO scen-w data before pongs=%u\n", pongs);
    static const int chans[2] = {6, 1};
    for (int i = 0; i < 2; i++) {
        printf("CAND scen-w switch %d err=0x%x\n", chans[i], (unsigned)esp_mesh_switch_channel(NULL, chans[i], 5));
        uint8_t primary = 0;
        wifi_second_chan_t second = 0;
        for (int t = 0; t < 300 && primary != chans[i]; t++) {
            vTaskDelay(pdMS_TO_TICKS(100));
            esp_wifi_get_channel(&primary, &second);
        }
        vTaskDelay(pdMS_TO_TICKS(8000));
        unsigned p = scen_pings(10 * (i + 1), 3);
        printf("CANDINFO scen-w channel now=%u want=%d child=%d pongs=%u\n", (unsigned)primary, chans[i], scen_child, p);
        scen_queries("after switch");
    }
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_V
// Scenario v (round F2, coordinator-approved 2026-12-20): duty signaling under mesh power save. This board
// is the child of the peer's fixed root (as in u); both nodes run mesh PS (the peer built with
// C3_PEER_MESH_PS, device duty 25 request). Once joined, this board asks the root for duty signaling
// ("c3m duty 3": the root calls esp_mesh_ps_duty_signaling(3)), signals its own duty the same way, and
// exchanges a few pings under PS. Channel 1 only; counts only. As in g, every send is non-blocking with the
// default TOS: the first board run blocked in a MESH_TOS_P2P esp_mesh_send under PS (the known g behaviour).
static esp_err_t scen_v_send(const char *text)
{
    mesh_data_t data = {.data = (uint8_t *)text, .size = strlen(text) + 1, .proto = MESH_PROTO_BIN, .tos = MESH_TOS_DEF};
    return esp_mesh_send(NULL, &data, MESH_DATA_P2P | MESH_DATA_NONBLOCK, NULL, 0);
}

static unsigned scen_v_pings(unsigned base, unsigned count)
{
    unsigned pongs = 0;
    for (unsigned n = base; n < base + count && scen_parent; n++) {
        char text[24];
        snprintf(text, sizeof text, "c3m ping %u", n);
        if (scen_v_send(text) == ESP_OK) {
            snprintf(text, sizeof text, "c3m pong %u", n);
            pongs += scen_expect(text, 30);
        }
    }
    return pongs;
}

static esp_err_t mesh_scenario_v(void)
{
    bool joined = scen_wait(&scen_parent, true, 900);
    printf("CAND scen-v parent joined=%d\n", joined);
    ESP_RETURN_ON_FALSE(joined, ESP_FAIL, "scen", "no parent");
    vTaskDelay(pdMS_TO_TICKS(2000));
    printf("CAND scen-v duty request err=0x%x\n", (unsigned)esp_mesh_set_active_duty_cycle(25, MESH_PS_DEVICE_DUTY_REQUEST));
    for (unsigned round = 0; round < 3 && scen_parent; round++) {
        printf("CAND scen-v ask duty err=0x%x\n", (unsigned)scen_v_send("c3m duty 3"));
        vTaskDelay(pdMS_TO_TICKS(3000));
        printf("CAND scen-v own duty signaling err=0x%x\n", (unsigned)esp_mesh_ps_duty_signaling(3));
        unsigned pongs = scen_v_pings(round * 10, 2);
        printf("CANDINFO scen-v round=%u pongs=%u running=%d active=%d parent=%d\n", round, pongs,
               esp_mesh_get_running_active_duty_cycle(), esp_mesh_is_device_active(), scen_parent);
        vTaskDelay(pdMS_TO_TICKS(8000));  /* idle under PS */
    }
    scen_child_queries("end");
    printf("CANDINFO scen-v parent joins=%u losses=%u\n", scen_parent_joins, scen_parent_losses);
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_PP1
#include "esp_private/wifi.h"
#include "esp_mesh_internal.h"
// Scenario pp1 (libpp triage board queue PP1, evidence/c3-snowball-08/libpp/triage-20261221.json): one board and the
// rig's own hostapd AP on channel 6 (security_ap wpa2-plain; per-round random SSID C3_MESH_SCEN_ROUTER and passphrase
// C3_MESH_SCEN_PSK). TX capped at C3_MESH_SCEN_TX_DBM and read back after every start and mode change; a manual
// country of channels 1-6 after every init, and every scan and join names channel 1 and/or 6, so the radio never
// leaves channels 1 and 6. Uplink frames go to the AP's BSSID with the local experimental EtherType 0x88b5 through
// esp_wifi_internal_tx (the z8 precedent). Counts only.
//   I. After esp_wifi_init, before esp_wifi_start: esp_wifi_statis_dump (all, then each module bit),
//      esp_mesh_set_6m_rate (true, false), esp_wifi_config_11b_rate (STA and AP, disable then enable).
//   J. Start and join.
//   P. Rejoin with STA protocol 11b only, then 11b/g (10 s of uplink each), then 11b/g/n/LR; then APSTA with the
//      SoftAP protocol including LR (SoftAP on 6, the STA's channel).
//   B. Joined: esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY).
//   C. APSTA with WIFI_PS_MIN_MODEM: SoftAP on 1, then the STA joins the AP on 6; at the STA CONNECTED event a
//      passive scan of channels 1 and 6 starts.
//   K. Joined with WIFI_PS_MIN_MODEM, idle, then repeated 1,500 ms passive scans of channel 6 only across the
//      keep-alive time.
//   R. Last: re-init with static_rx_buf_num 2 (the Kconfig minimum) and rx_ba_win 4; join; the AP sends 10 s of
//      frames to the board ("CANDHOST traffic"); then re-init with the default config.
#define PP1_INFO(call, what) printf("CANDINFO scen-pp1 %s err=0x%x\n", what, (unsigned)(call))
#define PP1_CAND(call, what) printf("CAND scen-pp1 %s err=0x%x\n", what, (unsigned)(call))
static volatile unsigned scen_pp1_conn, scen_pp1_disc, scen_pp1_scans;
static volatile bool scen_pp1_scan_on_connect;
static volatile esp_err_t scen_pp1_scan_err = ESP_FAIL;
static uint8_t scen_pp1_frame[14 + 36];

static void scen_pp1_on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    (void)base;
    (void)data;
    if (id == WIFI_EVENT_STA_CONNECTED) {
        scen_pp1_conn++;
        if (scen_pp1_scan_on_connect) {
            scen_pp1_scan_on_connect = false;
            wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                                       .channel_bitmap.ghz_2_channels = (1u << 1) | (1u << 6)};
            scen_pp1_scan_err = esp_wifi_scan_start(&scan, false);
        }
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        scen_pp1_disc++;
    } else if (id == WIFI_EVENT_SCAN_DONE) {
        scen_pp1_scans++;
    }
}

static bool scen_pp1_wait(volatile unsigned *counter, unsigned from, unsigned seconds)
{
    for (unsigned i = 0; i < seconds * 10; i++) {
        if (*counter != from)
            return true;
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return false;
}

static esp_err_t scen_pp1_cap(const char *what)
{
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), what);
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen-pp1 %s readback_qdbm=%d cap_qdbm=%d ok=%d\n", what, power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    return ESP_OK;
}

static esp_err_t scen_pp1_country(void)
{
    wifi_country_t c16 = {.cc = "US", .schan = 1, .nchan = 6, .policy = WIFI_COUNTRY_POLICY_MANUAL};
    SCEN_CHECK(esp_wifi_set_country(&c16), "scen-pp1 country US 1-6 manual");
    return ESP_OK;
}

/* stop, deinit, init (the diagnostic's own init has no NVS); start only when asked. */
static esp_err_t scen_pp1_init(wifi_init_config_t *init, const char *what, bool start)
{
    PP1_INFO(esp_wifi_stop(), "stop");
    PP1_INFO(esp_wifi_deinit(), "deinit");
    init->nvs_enable = 0;
    SCEN_CHECK(esp_wifi_init(init), what);
    SCEN_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen-pp1 storage");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-pp1 sta");
    ESP_RETURN_ON_ERROR(scen_pp1_country(), "scen", "country");
    if (!start)
        return ESP_OK;
    SCEN_CHECK(esp_wifi_start(), "scen-pp1 start");
    return scen_pp1_cap(what);
}

static bool scen_pp1_join(const char *what)
{
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, C3_MESH_SCEN_ROUTER, sizeof C3_MESH_SCEN_ROUTER - 1);
    memcpy(cfg.sta.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    cfg.sta.channel = 6;
    cfg.sta.failure_retry_cnt = 2;
    cfg.sta.pmf_cfg.capable = true;
    PP1_INFO(esp_wifi_set_config(WIFI_IF_STA, &cfg), what);
    unsigned conn = scen_pp1_conn;
    PP1_INFO(esp_wifi_connect(), what);
    bool joined = scen_pp1_wait(&scen_pp1_conn, conn, 40);
    printf("CAND scen-pp1 %s joined=%d\n", what, joined);
    return joined;
}

static void scen_pp1_leave(void)
{
    unsigned disc = scen_pp1_disc;
    PP1_INFO(esp_wifi_disconnect(), "disconnect");
    scen_pp1_wait(&scen_pp1_disc, disc, 10);
    vTaskDelay(pdMS_TO_TICKS(1000));
}

/* one 50-byte frame to the AP every 10 ms for the given time. */
static void scen_pp1_uplink(const char *what, unsigned seconds)
{
    wifi_ap_record_t ap = {0};
    uint8_t mac[6];
    esp_wifi_sta_get_ap_info(&ap);
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    memcpy(scen_pp1_frame, ap.bssid, 6);
    memcpy(scen_pp1_frame + 6, mac, 6);
    scen_pp1_frame[12] = 0x88;
    scen_pp1_frame[13] = 0xb5;
    unsigned sent = 0, busy = 0;
    for (unsigned i = 0; i < seconds * 100; i++) {
        if (esp_wifi_internal_tx(WIFI_IF_STA, scen_pp1_frame, sizeof scen_pp1_frame) == ESP_OK)
            sent++;
        else
            busy++;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    printf("CANDINFO scen-pp1 %s uplink sent=%u not_sent=%u\n", what, sent, busy);
}

static esp_err_t scen_pp1_softap(uint8_t channel, const char *what)
{
    wifi_config_t ap = {0};
    static const char ap_ssid[] = C3_MESH_SCEN_ROUTER "-p";
    memcpy(ap.ap.ssid, ap_ssid, sizeof ap_ssid - 1);
    ap.ap.ssid_len = sizeof ap_ssid - 1;
    memcpy(ap.ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    ap.ap.channel = channel;
    ap.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ap.ap.max_connection = 1;
    PP1_CAND(esp_wifi_set_config(WIFI_IF_AP, &ap), what);
    return scen_pp1_cap(what);
}

static esp_err_t libpp_sweep_pp1(void)
{
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_pp1_on_wifi, NULL), "scen", "events");

    /* I. Public calls between esp_wifi_init and esp_wifi_start. */
    wifi_init_config_t plain = WIFI_INIT_CONFIG_DEFAULT();
    ESP_RETURN_ON_ERROR(scen_pp1_init(&plain, "init i", false), "scen", "init i");
    PP1_CAND(esp_wifi_statis_dump(0x1f), "i statis_dump 0x1f");
    for (unsigned bit = 0; bit < 5; bit++) {
        char what[40];
        snprintf(what, sizeof what, "i statis_dump 0x%x", 1u << bit);
        PP1_CAND(esp_wifi_statis_dump(1u << bit), what);
    }
    PP1_CAND(esp_mesh_set_6m_rate(true), "i set_6m_rate true");
    PP1_CAND(esp_mesh_set_6m_rate(false), "i set_6m_rate false");
    PP1_CAND(esp_wifi_config_11b_rate(WIFI_IF_STA, true), "i config_11b_rate sta disable");
    PP1_CAND(esp_wifi_config_11b_rate(WIFI_IF_STA, false), "i config_11b_rate sta enable");
    PP1_CAND(esp_wifi_config_11b_rate(WIFI_IF_AP, true), "i config_11b_rate ap disable");
    PP1_CAND(esp_wifi_config_11b_rate(WIFI_IF_AP, false), "i config_11b_rate ap enable");
    SCEN_CHECK(esp_wifi_start(), "scen-pp1 start i");
    ESP_RETURN_ON_ERROR(scen_pp1_cap("start i"), "scen", "cap i");

    /* J. Join. */
    if (scen_pp1_join("j join")) {
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_pp1_leave();
    }

    /* P. Protocols. */
    static const struct { uint8_t proto; const char *what; unsigned uplink; } protos[] = {
        {WIFI_PROTOCOL_11B, "p join 11b", 10},
        {WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G, "p join 11bg", 10},
        {WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR, "p join 11bgn+lr", 3},
    };
    for (unsigned n = 0; n < 3; n++) {
        PP1_CAND(esp_wifi_set_protocol(WIFI_IF_STA, protos[n].proto), protos[n].what);
        if (!scen_pp1_join(protos[n].what))
            continue;
        vTaskDelay(pdMS_TO_TICKS(1000));
        scen_pp1_uplink(protos[n].what, protos[n].uplink);
        if (n == 2) {
            SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-pp1 p apsta");
            PP1_CAND(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N |
                                                          WIFI_PROTOCOL_LR), "p set_protocol ap bgn+lr");
            ESP_RETURN_ON_ERROR(scen_pp1_softap(6, "p softap ch6"), "scen", "softap p");
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
        scen_pp1_leave();
        if (n == 2) {
            SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-pp1 p back to sta");
            ESP_RETURN_ON_ERROR(scen_pp1_cap("p sta"), "scen", "cap p");
        }
    }
    PP1_CAND(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N),
             "p set_protocol sta bgn");

    /* B. Band mode while joined. */
    if (scen_pp1_join("b join")) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        PP1_CAND(esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY), "b set_band_mode 2g only");
        vTaskDelay(pdMS_TO_TICKS(5000));
        scen_pp1_leave();
    }

    /* C. APSTA with the default PS: SoftAP on 1, the STA joins on 6, a passive scan at CONNECTED. */
    PP1_CAND(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "c set_ps min modem");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA), "scen-pp1 c apsta");
    ESP_RETURN_ON_ERROR(scen_pp1_softap(1, "c softap ch1"), "scen", "softap c");
    vTaskDelay(pdMS_TO_TICKS(3000));
    unsigned scans = scen_pp1_scans;
    scen_pp1_scan_on_connect = true;
    if (scen_pp1_join("c join")) {
        bool done = scen_pp1_wait(&scen_pp1_scans, scans, 15);
        printf("CANDINFO scen-pp1 c scan at connect err=0x%x done=%d\n", (unsigned)scen_pp1_scan_err, done);
        uint8_t primary = 0;
        wifi_second_chan_t second;
        esp_wifi_get_channel(&primary, &second);
        printf("CANDINFO scen-pp1 c channel=%u\n", primary);
        vTaskDelay(pdMS_TO_TICKS(5000));
        wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 120,
                                   .channel_bitmap.ghz_2_channels = (1u << 1) | (1u << 6)};
        PP1_INFO(esp_wifi_scan_start(&scan, true), "c scan ch1+6 joined");
        esp_wifi_clear_ap_list();
        vTaskDelay(pdMS_TO_TICKS(3000));
        scen_pp1_leave();
    }
    scen_pp1_scan_on_connect = false;
    esp_wifi_clear_ap_list();
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-pp1 c back to sta");
    ESP_RETURN_ON_ERROR(scen_pp1_cap("c sta"), "scen", "cap c");

    /* K. Keep-alive time spanned by long passive scans of channel 6. */
    PP1_CAND(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), "k set_ps min modem");
    if (scen_pp1_join("k join")) {
        vTaskDelay(pdMS_TO_TICKS(8000));
        wifi_scan_config_t scan = {.scan_type = WIFI_SCAN_TYPE_PASSIVE, .scan_time.passive = 1500,
                                   .channel_bitmap.ghz_2_channels = 1u << 6};
        unsigned ok = 0;
        for (unsigned n = 0; n < 25; n++) {
            ok += esp_wifi_scan_start(&scan, true) == ESP_OK;
            esp_wifi_clear_ap_list();
        }
        printf("CANDINFO scen-pp1 k long scans ok=%u of 25\n", ok);
        scen_pp1_leave();
    }

    /* R. Smallest static RX buffer count, then AP-to-board frames. */
    wifi_init_config_t small = WIFI_INIT_CONFIG_DEFAULT();
    small.static_rx_buf_num = 2;
    small.rx_ba_win = 4;
    ESP_RETURN_ON_ERROR(scen_pp1_init(&small, "init r static_rx 2", true), "scen", "init r");
    if (scen_pp1_join("r join")) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        uint8_t mac[6];
        esp_wifi_get_mac(WIFI_IF_STA, mac);
        printf("CANDHOST traffic peer=%02x:%02x:%02x:%02x:%02x:%02x seconds=10\n", mac[0], mac[1], mac[2], mac[3],
               mac[4], mac[5]);
        vTaskDelay(pdMS_TO_TICKS(15000));
        PP1_INFO(esp_wifi_statis_dump(WIFI_STATIS_BUFFER), "r statis_dump buffer");
        scen_pp1_leave();
    }
    ESP_RETURN_ON_ERROR(scen_pp1_init(&plain, "init default end", true), "scen", "init end");

    esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, scen_pp1_on_wifi);
    printf("CANDINFO scen-pp1 connects=%u disconnects=%u scans=%u\n", scen_pp1_conn, scen_pp1_disc, scen_pp1_scans);
    puts("CAND scen-pp1 sweep done");
    return ESP_OK;
}
#endif

#ifdef C3_MESH_SCENARIO_J
// Scenario j (coordinator-approved 2026-12-20): the random-MAC auto-reset timer. Wi-Fi is re-initialised
// with the public wifi_init_config_t fields privacy_enhancements = true and rmac_auto_reset_int = 1
// (hour), started as an idle, disconnected STA, and left alone for just over an hour, so the timer
// (wifi_set_rmac_timer -> sta_set_rmac_restart -> ieee80211_sta_reset_rmac -> esp_sta_reset_rmac_process)
// fires once. No scan, no connect, no AP.
#define SCEN_J_IDLE_S 3720
static esp_err_t rmac_idle_j(void)
{
    SCEN_CHECK(esp_wifi_stop(), "scen-j stop");
    SCEN_CHECK(esp_wifi_deinit(), "scen-j deinit");
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.privacy_enhancements = true;
    init.rmac_auto_reset_int = 1;
    init.nvs_enable = 0;  /* as the diagnostic's own init: this image does not initialise NVS flash */
    SCEN_CHECK(esp_wifi_init(&init), "scen-j init privacy rmac=1h");
    SCEN_CHECK(esp_wifi_set_mode(WIFI_MODE_STA), "scen-j sta");
    SCEN_CHECK(esp_wifi_start(), "scen-j start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen-j tx power");
    for (unsigned s = 0; s < SCEN_J_IDLE_S; s += 600) {
        printf("CANDINFO scen-j idle %us of %us\n", s, (unsigned)SCEN_J_IDLE_S);
        vTaskDelay(pdMS_TO_TICKS(1000u * (SCEN_J_IDLE_S - s < 600 ? SCEN_J_IDLE_S - s : 600)));
    }
    puts("CAND scen-j idle done");
    return ESP_OK;
}
#endif

static esp_err_t mesh_scenario_body(void)
{
#ifdef C3_MESH_SCENARIO_QR1
    static volatile bool scen_qr1_only = true;  /* as scenario h: the body below stays linked */
    if (scen_qr1_only)
        return stored_records_qr1();
#endif
#ifdef C3_MESH_SCENARIO_QS3
    static volatile bool scen_qs3_only = true;  /* as scenario h: the body below stays linked */
    if (scen_qs3_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return roc_stream_qs3();
    }
#endif
#ifdef C3_MESH_SCENARIO_QS2
    static volatile bool scen_qs2_only = true;  /* as scenario h: the body below stays linked */
    if (scen_qs2_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return owe_bssid_qs2();
    }
#endif
#ifdef C3_MESH_SCENARIO_QS1
    static volatile bool scen_qs1_only = true;  /* as scenario h: the body below stays linked */
    if (scen_qs1_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return softap_sae_ps_qs1();
    }
#endif
#ifdef C3_MESH_SCENARIO_PP1
    static volatile bool scen_pp1_only = true;  /* as scenario h: the body below stays linked */
    if (scen_pp1_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return libpp_sweep_pp1();
    }
#endif
#if defined(C3_MESH_SCENARIO_Q) || defined(C3_MESH_SCENARIO_R) || defined(C3_MESH_SCENARIO_S)
    static volatile bool scen_qr_only = true;  /* as scenario h: the body below stays linked */
    if (scen_qr_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return espnow_encrypted_qr();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z9
    static volatile bool scen_z9_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z9_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return owe_transition_z9();
    }
#endif
#if defined(C3_MESH_SCENARIO_Z8) || defined(C3_MESH_SCENARIO_PQ2)
    static volatile bool scen_z8_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z8_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return softap_two_stations_z8();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z7
    static volatile bool scen_z7_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z7_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return triage_q1_z7();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z6
    static volatile bool scen_z6_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z6_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return csi_z6();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z5
    static volatile bool scen_z5_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z5_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return softap_stations_z5();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z4
    static volatile bool scen_z4_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z4_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return profiles_z4();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z3
    static volatile bool scen_z3_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z3_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return rmac_sta_z3();
    }
#endif
#ifdef C3_MESH_SCENARIO_Z1
    static volatile bool scen_z1_only = true;  /* as scenario h: the body below stays linked */
    if (scen_z1_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return ap_features_z1();
    }
#endif
#ifdef C3_MESH_SCENARIO_Y
    static volatile bool scen_y_only = true;  /* as scenario h: the body below stays linked */
    if (scen_y_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return api_variants_y();
    }
#endif
#ifdef C3_MESH_SCENARIO_P
    static volatile bool scen_p_only = true;  /* as scenario h: the body below stays linked */
    if (scen_p_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return api_variants_p();
    }
#endif
#if defined(C3_MESH_SCENARIO_N) || defined(C3_MESH_SCENARIO_O)
    static volatile bool scen_no_only = true;  /* as scenario h: the body below stays linked */
    if (scen_no_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return legacy_cipher_no();
    }
#endif
#if defined(C3_MESH_SCENARIO_L) || defined(C3_MESH_SCENARIO_M)
    static volatile bool scen_lm_only = true;  /* as scenario h: the body below stays linked */
    if (scen_lm_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return transition_disable_lm();
    }
#endif
#ifdef C3_MESH_SCENARIO_K
    static volatile bool scen_k_only = true;  /* as scenario h: the body below stays linked */
    if (scen_k_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return lifecycle_k();
    }
#endif
#ifdef C3_MESH_SCENARIO_J
    static volatile bool scen_j_only = true;  /* as scenario h: the body below stays linked */
    if (scen_j_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return rmac_idle_j();
    }
#endif
#ifdef C3_MESH_SCENARIO_I
    static volatile bool scen_i_only = true;  /* as scenario h: the body below stays linked */
    if (scen_i_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return timer_sweep_i();
    }
#endif
#ifdef C3_MESH_SCENARIO_H
    /* A volatile flag rather than a plain return: the scenario body below stays compiled and linked, so
     * the image links the same code as the other scenarios (the build's linkage audit checks that). */
    static volatile bool scen_h_only = true;
    if (scen_h_only) {
        ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
        return api_sweep_h();
    }
#endif
    ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "scen", "storage");
    SCEN_CHECK(esp_mesh_init(), "scen mesh init");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(MESH_EVENT, ESP_EVENT_ANY_ID, scen_on_mesh, NULL), "scen", "events");
#if !defined(C3_MESH_SCENARIO_B) && !defined(C3_MESH_SCENARIO_F) && !defined(C3_MESH_SCENARIO_G) && !defined(C3_MESH_SCENARIO_U) && !defined(C3_MESH_SCENARIO_V) && !defined(C3_MESH_SCENARIO_X) && !defined(C3_MESH_SCENARIO_M2) && !defined(C3_MESH_SCENARIO_M3) && !defined(C3_MESH_SCENARIO_M4) && !defined(C3_MESH_SCENARIO_QS4A) && !defined(C3_MESH_SCENARIO_QS4E) && !defined(C3_MESH_SCENARIO_QS5)  // qs4a, qs4e, qs5: child of the peer root; m2, m4: child of the peer root; m3: self-organised; b, f, g, u, v: this board is the child of the peer's fixed root; x: elected; this board is the child of the peer's fixed root
    SCEN_CHECK(esp_mesh_set_type(MESH_ROOT), "scen mesh root");
#endif
#if !defined(C3_MESH_SCENARIO_X) && !defined(C3_MESH_SCENARIO_M3)  // x, m3: self-organised, no fixed root
    SCEN_CHECK(esp_mesh_fix_root(true), "scen mesh fix root");
#endif
#if defined(C3_MESH_SCENARIO_QS4C) || defined(C3_MESH_SCENARIO_QS4D)
    SCEN_CHECK(esp_mesh_allow_root_conflicts(false), "scen mesh root conflicts off");  /* QUEUE-2 S4 B redo */
#endif
#ifdef C3_MESH_SCENARIO_QS5
    SCEN_CHECK(esp_mesh_set_max_layer(4), "scen mesh max layer");  /* S5 redo: MESH_NODE at layer 3 needs max > 3 */
#else
    SCEN_CHECK(esp_mesh_set_max_layer(2), "scen mesh max layer");
#endif
#if defined(C3_MESH_SCENARIO_C) || defined(C3_MESH_SCENARIO_G) || defined(C3_MESH_SCENARIO_V) || defined(C3_MESH_SCENARIO_M1)
    SCEN_CHECK(esp_mesh_enable_ps(), "scen mesh ps on");
    SCEN_CHECK(esp_mesh_set_ap_assoc_expire(60), "scen mesh assoc expire");  // longer under PS (IDF example)
#else
    SCEN_CHECK(esp_mesh_disable_ps(), "scen mesh ps off");
    SCEN_CHECK(esp_mesh_set_ap_assoc_expire(10), "scen mesh assoc expire");
#endif
    mesh_cfg_t cfg = MESH_INIT_CONFIG_DEFAULT();
    memcpy(cfg.mesh_id.addr, scen_mesh_id, 6);
    cfg.channel = C3_SCAN_CHANNEL;
#ifdef C3_MESH_SCENARIO_U
    cfg.allow_channel_switch = true;  /* round F2: the child follows the root's announced switch (1 <-> 6) */
#else
    cfg.allow_channel_switch = false;
#endif
    cfg.router.ssid_len = sizeof C3_MESH_SCEN_ROUTER - 1;  // random, nonexistent: no router is joined (x: the rig AP)
    memcpy(cfg.router.ssid, C3_MESH_SCEN_ROUTER, cfg.router.ssid_len);
#if defined(C3_MESH_SCENARIO_X) || defined(C3_MESH_SCENARIO_M3) || defined(C3_MESH_SCENARIO_QS4A) || defined(C3_MESH_SCENARIO_QS4B) || defined(C3_MESH_SCENARIO_QS4C) || defined(C3_MESH_SCENARIO_QS4D) || defined(C3_MESH_SCENARIO_QS4E) || defined(C3_MESH_SCENARIO_QS5) || defined(C3_MESH_SCENARIO_QS6)
    memcpy(cfg.router.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
#endif
#ifdef C3_MESH_SCENARIO_M4
    static const uint8_t m4_router_bssid[6] = {0x02, 0x43, 0x33, 0x50, 0x52, 0x01};  /* the rig AP's BSSID; no AP is up */
    memcpy(cfg.router.bssid, m4_router_bssid, 6);
#endif
    SCEN_CHECK(esp_mesh_set_ap_authmode(WIFI_AUTH_WPA2_PSK), "scen mesh ap authmode");
    cfg.mesh_ap.max_connection = 1;
    cfg.mesh_ap.nonmesh_max_connection = 0;
    memcpy(cfg.mesh_ap.password, C3_MESH_SCEN_PSK, sizeof C3_MESH_SCEN_PSK - 1);
    SCEN_CHECK(esp_mesh_set_config(&cfg), "scen mesh config");
#if defined(C3_MESH_SCENARIO_QS5) && !defined(C3_QS5_TXSTEER)
    SCEN_CHECK(esp_mesh_set_self_organized(false, false), "scen mesh self-organised off");  /* manual parent below */
#endif
#ifdef C3_QS5_TXSTEER
    scen_qs5_steer_paras();
#endif
    SCEN_CHECK(esp_mesh_start(), "scen mesh start");
    SCEN_CHECK(esp_wifi_set_max_tx_power(C3_MESH_SCEN_TX_DBM * 4), "scen tx power");
    int8_t power = 0;
    esp_wifi_get_max_tx_power(&power);
    printf("CAND scen tx power readback_qdbm=%d cap_qdbm=%d ok=%d\n", power, C3_MESH_SCEN_TX_DBM * 4,
           power <= C3_MESH_SCEN_TX_DBM * 4);
    ESP_RETURN_ON_FALSE(power <= C3_MESH_SCEN_TX_DBM * 4, ESP_FAIL, "scen", "TX power above cap");
    esp_err_t status = ESP_ERR_NOT_SUPPORTED;
#if defined(C3_MESH_SCENARIO_A)
    status = mesh_scenario_a();
#elif defined(C3_MESH_SCENARIO_B)
    status = mesh_scenario_b();
#elif defined(C3_MESH_SCENARIO_C)
    status = mesh_scenario_c();
#elif defined(C3_MESH_SCENARIO_D)
    status = mesh_scenario_d();
#elif defined(C3_MESH_SCENARIO_E)
    status = mesh_scenario_e();
#elif defined(C3_MESH_SCENARIO_F)
    status = mesh_scenario_f();
#elif defined(C3_MESH_SCENARIO_G)
    status = mesh_scenario_g();
#elif defined(C3_MESH_SCENARIO_U)
    status = mesh_scenario_u();
#elif defined(C3_MESH_SCENARIO_V)
    status = mesh_scenario_v();
#elif defined(C3_MESH_SCENARIO_W)
    status = mesh_scenario_w();
#elif defined(C3_MESH_SCENARIO_X)
    status = mesh_scenario_x();
#elif defined(C3_MESH_SCENARIO_M1)
    status = mesh_scenario_m1();
#elif defined(C3_MESH_SCENARIO_M2)
    status = mesh_scenario_m2();
#elif defined(C3_MESH_SCENARIO_M3)
    status = mesh_scenario_m3();
#elif defined(C3_MESH_SCENARIO_M4)
    status = mesh_scenario_m4();
#elif defined(C3_MESH_SCENARIO_QS4A) || defined(C3_MESH_SCENARIO_QS4B) || defined(C3_MESH_SCENARIO_QS4C) || defined(C3_MESH_SCENARIO_QS4D)
    status = mesh_scenario_qs4();
#elif defined(C3_MESH_SCENARIO_QS4E)
    status = mesh_scenario_qs4e();
#elif defined(C3_MESH_SCENARIO_QS5)
    status = mesh_scenario_qs5();
#elif defined(C3_MESH_SCENARIO_QS6)
    status = mesh_scenario_qs6();
#endif
    SCEN_CHECK(esp_mesh_stop(), "scen mesh stop");
    esp_event_handler_unregister(MESH_EVENT, ESP_EVENT_ANY_ID, scen_on_mesh);
    SCEN_CHECK(esp_mesh_deinit(), "scen mesh deinit");
    printf("CAND scen status=%s\n", esp_err_to_name(status));
    return status;
}

// esp_mesh_stop() needs more stack than the diagnostic's main task has, so run in a task.
static volatile esp_err_t scen_status;
static volatile bool scen_finished;
static void scen_task(void *arg)
{
    (void)arg;
    scen_status = mesh_scenario_body();
    scen_finished = true;
    vTaskDelete(NULL);
}
#endif

static esp_err_t rate_probe_body(void)
{
#ifdef C3_MESH_SCENARIOS
    scen_finished = false;
    ESP_RETURN_ON_FALSE(xTaskCreate(scen_task, "scen", 8192, NULL, 5, NULL) == pdPASS, ESP_ERR_NO_MEM, "scen", "task");
#ifdef C3_MESH_SCENARIO_J
    const unsigned scen_polls = (SCEN_J_IDLE_S + 600) * 10;  /* scenario j idles for just over an hour */
#else
    const unsigned scen_polls = 6000;
#endif
    for (unsigned i = 0; i < scen_polls && !scen_finished; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    ESP_RETURN_ON_FALSE(scen_finished, ESP_ERR_TIMEOUT, "scen", "scenario task did not finish");
    return scen_status;
#endif
    // capture-passive-pair owns this isolated, address-pinned AP. Its network
    // has no IPv4 or IPv6 connectivity. All C3 configuration is in RAM.
    wifi_config_t station = {
        .sta = {
            .ssid = C3_AP_SSID,
            .bssid_set = true,
            .bssid = {C3_AP_BSSID_BYTES},
            .channel = C3_SCAN_CHANNEL,
        },
    };
#ifndef C3_AP_SECURITY_OWE  // OWE takes no passphrase
    if (sizeof C3_AP_PSK > 1) {
        // The host AP runs WPA2-CCMP with this build-time PSK (C3_AP_PSK).
        memcpy(station.sta.password, C3_AP_PSK, sizeof C3_AP_PSK);
        station.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    }
#endif
    // Opt-in hostapd profiles (tools/security_ap.py): every one requires PMF.
#if defined(C3_AP_SECURITY_WPA3_TRANSITION_PMF) || defined(C3_AP_SECURITY_WPA3_SAE) || defined(C3_AP_SECURITY_OWE)
    station.sta.pmf_cfg.required = true;
    station.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
#endif
#ifdef C3_SECURITY_WORKLOADS
    /* Group C: our own AP is RSN with TKIP only, which the stack grades as WPA_PSK (2), below the
     * WPA2_PSK threshold ("authmode threshold failure, (recvd, thresh): (2, 3)"). */
    station.sta.threshold.authmode = WIFI_AUTH_WPA_PSK;
#endif
#if defined(C3_AP_SECURITY_WPA3_SAE)
    station.sta.threshold.authmode = WIFI_AUTH_WPA3_PSK;
#elif defined(C3_AP_SECURITY_OWE)
    station.sta.threshold.authmode = WIFI_AUTH_OWE;
    station.sta.owe_enabled = 1;  // without it the stack refuses an OWE-only threshold
#endif
#if defined(C3_AP_SECURITY_WPA3_TRANSITION_PMF)
    puts("RATE ap security=wpa3-transition-pmf");
#elif defined(C3_AP_SECURITY_WPA3_SAE)
    puts("RATE ap security=wpa3-sae");
#elif defined(C3_AP_SECURITY_OWE)
    puts("RATE ap security=owe");
#endif
    ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), "rates", "storage");
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_STA, &station), "rates", "STA config");
    // esp_wifi_sta_get_ap_info() already succeeds in the auth state, so wait for
    // the connected event: after association, and after the 4-way handshake on WPA2.
    sta_connected = false;
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_sta_connected, NULL),
                        "rates", "connected handler");
    ESP_RETURN_ON_ERROR(esp_wifi_connect(), "rates", "associate");
    for (unsigned i = 0; i < 100 && !sta_connected; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    esp_event_handler_unregister(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_sta_connected);
    ESP_RETURN_ON_FALSE(sta_connected, ESP_FAIL, "rates", "no connected event from the controlled AP");
    vTaskDelay(pdMS_TO_TICKS(500));  // let post-association traffic (ADDBA, keys) settle
    wifi_ap_record_t record;
    esp_err_t status = esp_wifi_sta_get_ap_info(&record);
    ESP_RETURN_ON_ERROR(status, "rates", "waiting for the controlled AP");
    ESP_RETURN_ON_FALSE(memcmp(record.bssid, station.sta.bssid, 6) == 0, ESP_FAIL, "rates", "wrong AP");
    puts("RATE controlled association passed");
#ifdef C3_EXTRA_WORKLOADS
    ESP_RETURN_ON_ERROR(sta_extra_workloads(&station), "rates", "extra STA workloads");
#endif

    // Construct beacons in the retail AP path. The diagnostic starts a private
    // hidden AP briefly, with credentials generated for this boot.
    wifi_config_t access_point = {
        .ap = {
            .ssid = C3_PROBE_SSID,
            .channel = C3_SCAN_CHANNEL,
            .authmode = WIFI_AUTH_WPA2_PSK,
            .ssid_hidden = true,
            .max_connection = 1,
        },
    };
#if defined(C3_AP_SECURITY_WPA3_TRANSITION_PMF)
    access_point.ap.pmf_cfg.required = true;  // the host joins with PMF required
#elif defined(C3_AP_SECURITY_WPA3_SAE)
    access_point.ap.authmode = WIFI_AUTH_WPA3_PSK;  // the host joins with SAE
    access_point.ap.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    access_point.ap.pmf_cfg.required = true;
#endif
#ifdef C3_SOFTAP_PMF
    /* Group C (iii): WPA2-PSK/CCMP SoftAP with PMF required; the host joins with PMF (--softap-pmf). */
    access_point.ap.pmf_cfg.required = true;
#endif
    if (sizeof C3_PROBE_PSK > 1) {
        // The host joins this SoftAP in the client phase, so its PSK is fixed at build time.
        memcpy(access_point.ap.password, C3_PROBE_PSK, sizeof C3_PROBE_PSK);
    } else {
        for (unsigned i = 0; i < 4; i++) {
            snprintf((char *)access_point.ap.password + 8 * i, 9, "%08" PRIx32, esp_random());
        }
    }
    ESP_RETURN_ON_ERROR(esp_wifi_stop(), "rates", "stop station");
    ESP_RETURN_ON_ERROR(esp_wifi_set_mode(WIFI_MODE_AP), "rates", "AP mode");
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_AP, &access_point), "rates", "AP config");
    ESP_RETURN_ON_ERROR(esp_wifi_start(), "rates", "AP start");
    vTaskDelay(pdMS_TO_TICKS(400));
    puts("RATE beacon workload passed");
    uint8_t primary;
    wifi_second_chan_t secondary;
#ifdef C3_SOFTAP_STAY
    /* Group C2: the SoftAP stays on the scan channel (no channel change); the host joins it there. */
    ESP_RETURN_ON_ERROR(esp_wifi_get_channel(&primary, &secondary), "rates", "read AP channel");
    printf("RATE AP stayed on channel %u\n", primary);
#else
    // Request an ordinary channel change while this diagnostic owns the AP.
#if defined(C3_REACH_HOME_CHANNELS)
    /* Bench radio rule: switch only between channels 1 and 6. */
    access_point.ap.channel = C3_SCAN_CHANNEL == 1 ? 6 : 1;
#else
    access_point.ap.channel = C3_SCAN_CHANNEL == 11 ? 10 : C3_SCAN_CHANNEL + 1;
#endif
    access_point.ap.csa_count = 3;
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_AP, &access_point), "rates", "switch AP channel");
    vTaskDelay(pdMS_TO_TICKS(750));
    ESP_RETURN_ON_ERROR(esp_wifi_get_channel(&primary, &secondary), "rates", "read AP channel");
    ESP_RETURN_ON_FALSE(primary == access_point.ap.channel, ESP_FAIL, "rates", "AP channel mismatch");
    printf("RATE AP changed channel from %u to %u\n", C3_SCAN_CHANNEL, primary);
#endif
#ifdef C3_SOFTAP_CLIENT
    // The host now leaves its own AP and joins this SoftAP as a WPA2 station.
    printf("RATE softap ready channel=%u\n", primary);
    wifi_sta_list_t stations = {0};
    for (unsigned i = 0; i < 900 && stations.num == 0; i++) {  // up to 90 s for the host to join
        vTaskDelay(pdMS_TO_TICKS(100));
        ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_list(&stations), "rates", "station list");
    }
    ESP_RETURN_ON_FALSE(stations.num == 1, ESP_FAIL, "rates", "no station joined the SoftAP");
    // Give the 4-way handshake and a few data frames time to complete.
    vTaskDelay(pdMS_TO_TICKS(4000));
    ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_list(&stations), "rates", "station list");
    ESP_RETURN_ON_FALSE(stations.num == 1, ESP_FAIL, "rates", "station left the SoftAP");
    printf("RATE softap client passed rssi=%d\n", stations.sta[0].rssi);
#ifdef C3_SOFTAP_STAY
    /* Group C2: the host leaves on its own (a protected deauth under C3_SOFTAP_PMF) and rejoins. */
    puts("RATE softap leave-rejoin");
    for (unsigned i = 0; i < 300 && stations.num != 0; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_list(&stations), "rates", "station list");
    }
    printf("CAND softap host left=%d\n", stations.num == 0);
    for (unsigned i = 0; i < 900 && stations.num == 0; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_list(&stations), "rates", "station list");
    }
    ESP_RETURN_ON_FALSE(stations.num == 1, ESP_FAIL, "rates", "host did not rejoin the SoftAP");
    vTaskDelay(pdMS_TO_TICKS(4000));
    ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_list(&stations), "rates", "station list");
    ESP_RETURN_ON_FALSE(stations.num == 1, ESP_FAIL, "rates", "station left after rejoining");
    puts("CAND softap host rejoined");
#endif
#ifdef C3_CANDIDATE_WORKLOADS
    ESP_RETURN_ON_ERROR(cand_ap_workloads(), "rates", "candidate SoftAP workloads");
#endif
#ifdef C3_EXTRA_WORKLOADS
    uint16_t station_aid = 0;
    ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_aid(stations.sta[0].mac, &station_aid), "extra", "station aid");
    ESP_RETURN_ON_ERROR(esp_wifi_deauth_sta(station_aid), "extra", "deauth");
    bool left = false;
    for (unsigned i = 0; i < 50 && !left; i++) {
        vTaskDelay(pdMS_TO_TICKS(100));
        ESP_RETURN_ON_ERROR(esp_wifi_ap_get_sta_list(&stations), "extra", "station list");
        left = stations.num == 0;
    }
    ESP_RETURN_ON_FALSE(left, ESP_FAIL, "extra", "station not removed by deauth");
    printf("RATE extra softap deauth passed aid=%u\n", station_aid);
#endif
#endif
    for (size_t i = 0; trace[i].name; i++) {
        printf("RATE caller %s return=0x%" PRIxPTR "\n", trace[i].name,
               __atomic_load_n(&trace[i].return_address, __ATOMIC_RELAXED));
    }
    for (size_t w = 0; watch[w].name; w++) {
        printf("RATE callers %s returns=", watch[w].name);
        for (size_t k = 0; k < WATCH_CALLERS && watch[w].callers[k]; k++) {
            printf("%s0x%" PRIxPTR, k ? "," : "", watch[w].callers[k]);
        }
        printf(" more=%" PRIu32 "\n", watch[w].more);
    }
    return ESP_OK;
}

esp_err_t rate_probe(void)
{
    esp_err_t status = rate_probe_body();
#ifdef C3_CANDIDATE_WORKLOADS
    if (status == ESP_OK) {
        // Teardown inside the coverage window: restore defaults, stop and deinit. The
        // diagnostic's own stop/deinit afterwards then return "not init" in both images.
#ifdef C3_DOWNLINK_WORKLOADS
        /* (iv), coordinator ruling 2026-12-19: stop and deinit with the heap exhausted through malloc
         * (a few hundred bytes kept), then free. The return codes depend on each image's own heap
         * headroom, so they are CANDINFO. */
        void *hogs = NULL;
        size_t chunk = 4096, held = 0;
        while (chunk >= 16) {
            if (heap_caps_get_free_size(MALLOC_CAP_8BIT) <= 300 + chunk) {
                chunk /= 2;
                continue;
            }
            void **block = malloc(chunk);
            if (block == NULL) {
                chunk /= 2;
                continue;
            }
            *block = hogs;
            hogs = block;
            held += chunk;
        }
        size_t left = heap_caps_get_free_size(MALLOC_CAP_8BIT);
        esp_err_t restore = esp_wifi_restore(), stop = esp_wifi_stop(), deinit = esp_wifi_deinit();
        while (hogs) {
            void *next = *(void **)hogs;
            free(hogs);
            hogs = next;
        }
        printf("CANDINFO lowheap held=%u left=%u restore=0x%x stop=0x%x deinit=0x%x\n", (unsigned)held,
               (unsigned)left, (unsigned)restore, (unsigned)stop, (unsigned)deinit);
        puts("CAND lowheap teardown returned");
#else
        printf("CAND restore err=0x%x\n", (unsigned)esp_wifi_restore());
        printf("CAND final stop err=0x%x\n", (unsigned)esp_wifi_stop());
        printf("CAND deinit err=0x%x\n", (unsigned)esp_wifi_deinit());
#endif
    }
#endif
#ifdef C3_COVERAGE
    // Dumped on failure too, so a failing run still shows which code it reached.
    unsigned covered = 0;
    for (size_t i = 0; i < COVER_SLOTS; i++) {
        if (cover[i].function) {
            printf("COVER fn=0x%08" PRIxPTR " caller=0x%08" PRIxPTR "\n", cover[i].function, cover[i].caller);
            covered++;
        }
    }
    printf("COVER done functions=%u overflow=%" PRIu32 "\n", covered, cover_overflow);
#endif
#ifdef C3_WRAP_TRACE
    extern void c3_wrap_trace_dump(void);  // generated by tools/wrap_trace.py
    c3_wrap_trace_dump();
#endif
#ifdef C3_STATE_DUMP
    extern void c3_state_dump_print(void);  // generated by tools/mesh_state_dump/gen.py
    c3_state_dump_print();
#endif
    return status;
}
