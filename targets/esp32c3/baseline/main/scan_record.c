/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "scan_record.h"

#include <stdatomic.h>
#include <stdio.h>

#include "esp_err.h"
#include "esp_wifi_types.h"
#include "scan_queue_abi.h"

#ifdef C3_COMPARE_AP_RECORD
extern esp_err_t wifi_copy_ap_record_retail(wifi_ap_record_t *record, const uint8_t *entry);
static atomic_uint comparisons;
static atomic_uint mismatches;
#endif

enum {
    ENTRY_SSID_OFFSET = 10,
    ENTRY_SSID_LENGTH = 42,
    ENTRY_PRIMARY_CHANNEL = 43,
    ENTRY_SECONDARY_CHANNEL = 44,
    ENTRY_RSSI = 45,
    ENTRY_AUTH = 46,
    ENTRY_LOW_RATE = 60,
    ENTRY_PAIRWISE = 64,
    ENTRY_GROUP = 68,
    ENTRY_WPS = 72,
    ENTRY_PHY_MODES = 76,
    ENTRY_COUNTRY = 80,
    ENTRY_ANTENNA = 92,
    ENTRY_FTM_RESPONDER = 93,
    RECORD_FLAGS = 64,
};

_Static_assert(sizeof(wifi_ap_record_t) == 92, "C3 public AP record size");
_Static_assert(offsetof(wifi_ap_record_t, country) == RECORD_FLAGS + sizeof(uint32_t),
               "C3 public AP flags layout");
_Static_assert(sizeof(wifi_country_t) == 12, "C3 public country record size");

static wifi_auth_mode_t public_auth(unsigned auth)
{
    switch (auth) {
        case 19:
            return WIFI_AUTH_WPA2_PSK;
        case 20:
            return WIFI_AUTH_WPA3_PSK;
        case 21:
            return WIFI_AUTH_WPA2_WPA3_PSK;
        default:
            return (wifi_auth_mode_t)auth;
    }
}

static uint32_t public_flags(const uint8_t *entry, unsigned auth)
{
    uint32_t phy_modes;
    memcpy(&phy_modes, entry + ENTRY_PHY_MODES, sizeof(phy_modes));
    uint32_t flags = (phy_modes & 7u) | ((uint32_t)(entry[ENTRY_LOW_RATE] & 1u) << 3) |
                     ((uint32_t)entry[ENTRY_WPS] << 7) |
                     ((uint32_t)entry[ENTRY_FTM_RESPONDER] << 8);
    // The copy routine sets DPP support separately from the ordinary AP flags.
    bool dpp = auth == 13 || (auth >= 19 && auth <= 21);
    return (flags & 0x18fu) | ((uint32_t)dpp << 10);
}

static void copy_record(wifi_ap_record_t *record, const uint8_t *entry)
{
    memset(record, 0, sizeof(*record));
    memcpy(record->bssid, entry + ENTRY_BSSID_OFFSET, sizeof(record->bssid));
    memcpy(record->ssid, entry + ENTRY_SSID_OFFSET, entry[ENTRY_SSID_LENGTH]);
    record->primary = entry[ENTRY_PRIMARY_CHANNEL];
    record->second = (wifi_second_chan_t)entry[ENTRY_SECONDARY_CHANNEL];
    record->rssi = (int8_t)entry[ENTRY_RSSI];
    unsigned auth = entry[ENTRY_AUTH];
    record->authmode = public_auth(auth);
    memcpy(&record->pairwise_cipher, entry + ENTRY_PAIRWISE, sizeof(record->pairwise_cipher));
    memcpy(&record->group_cipher, entry + ENTRY_GROUP, sizeof(record->group_cipher));
    unsigned antenna = entry[ENTRY_ANTENNA];
    record->ant = antenna < WIFI_ANT_MAX ? (wifi_ant_t)antenna : WIFI_ANT_MAX;
    uint32_t flags = public_flags(entry, auth);
    memcpy((uint8_t *)record + RECORD_FLAGS, &flags, sizeof(flags));
    memcpy(&record->country, entry + ENTRY_COUNTRY, sizeof(record->country));
    record->bandwidth = record->second == WIFI_SECOND_CHAN_NONE ? WIFI_BW20 : WIFI_BW40;
}

esp_err_t wifi_copy_ap_record(wifi_ap_record_t *record, const uint8_t *entry)
{
    if (record == NULL || entry == NULL) {
        return ESP_ERR_INVALID_ARG;
    }

    // Scan population supplies at most 32 SSID bytes in the private queue node.
    if (entry[ENTRY_SSID_LENGTH] >= sizeof(record->ssid)) {
#ifdef C3_COMPARE_AP_RECORD
        atomic_fetch_add_explicit(&mismatches, 1, memory_order_relaxed);
#endif
        return ESP_ERR_INVALID_ARG;
    }

#ifdef C3_COMPARE_AP_RECORD
    uint8_t original[BSS_NODE_SIZE];
    wifi_ap_record_t retail;
    memcpy(original, entry, sizeof(original));
    memset(&retail, 0xa5, sizeof(retail));
    esp_err_t expected = wifi_copy_ap_record_retail(&retail, entry);
    bool retail_unchanged = memcmp(original, entry, sizeof(original)) == 0;
#endif
    copy_record(record, entry);
#ifdef C3_COMPARE_AP_RECORD
    if (expected != ESP_OK || memcmp(record, &retail, sizeof(retail)) != 0 ||
        !retail_unchanged || memcmp(original, entry, sizeof(original)) != 0) {
        atomic_fetch_add_explicit(&mismatches, 1, memory_order_relaxed);
    }
    atomic_fetch_add_explicit(&comparisons, 1, memory_order_relaxed);
#endif
    return ESP_OK;
}

#ifdef C3_COMPARE_AP_RECORD
static bool null_arguments_match(void)
{
    const uint8_t entry[BSS_NODE_SIZE] = {0};
    wifi_ap_record_t source;
    wifi_ap_record_t retail;
    uint8_t original[sizeof(source)];
    memset(original, 0xa5, sizeof(original));
    memcpy(&source, original, sizeof(source));
    memcpy(&retail, original, sizeof(retail));

    return wifi_copy_ap_record(NULL, entry) == ESP_ERR_INVALID_ARG &&
           wifi_copy_ap_record_retail(NULL, entry) == ESP_ERR_INVALID_ARG &&
           wifi_copy_ap_record(&source, NULL) == ESP_ERR_INVALID_ARG &&
           wifi_copy_ap_record_retail(&retail, NULL) == ESP_ERR_INVALID_ARG &&
           wifi_copy_ap_record(NULL, NULL) == ESP_ERR_INVALID_ARG &&
           wifi_copy_ap_record_retail(NULL, NULL) == ESP_ERR_INVALID_ARG &&
           memcmp(&source, original, sizeof(source)) == 0 &&
           memcmp(&retail, original, sizeof(retail)) == 0;
}

void scan_record_reset(void)
{
    atomic_store_explicit(&comparisons, 0, memory_order_relaxed);
    atomic_store_explicit(&mismatches, 0, memory_order_relaxed);
}

bool scan_record_report(void)
{
    unsigned checked = atomic_load_explicit(&comparisons, memory_order_relaxed);
    unsigned failed = atomic_load_explicit(&mismatches, memory_order_relaxed);
    bool null_arguments = null_arguments_match();
    bool pass = checked != 0 && failed == 0 && null_arguments;
    printf("SCAN RECORD %s comparisons=%u mismatches=%u null_arguments=%s\n",
           pass ? "PASS" : "FAIL", checked, failed, null_arguments ? "pass" : "fail");
    return pass;
}
#endif
