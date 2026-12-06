/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/dynamic_cs.h"
#include "net80211/wifi_defs.h"

/* Data and BSS globals extracted from pinned ieee80211_sta.o */
uint8_t g_dynamic_cs[NET80211_DYNAMIC_CS_SIZE] = {
    (uint8_t)NET80211_DYNAMIC_CS_DEFAULT_LOWER,
    (uint8_t)NET80211_DYNAMIC_CS_DEFAULT_UPPER,
    0x00, NET80211_DYNAMIC_CS_DEFAULT_MARGIN,
    0x00, 0x00, 0x00, 0x00,
    (uint8_t)NET80211_DYNAMIC_CS_DEFAULT_LOWER, 0x00, 0x00, 0x00,
};
uint8_t send_deauth = 1;

uint8_t sta_csa_timer[20];
void *s_eapol_txdone_cb;
uint8_t send_wake_null_timer[20];
uint8_t esp_test_dump_htc;
void *sta_rxcb;
uint8_t rssi_index;
int32_t rssi_saved[2];
uint8_t in_rssi_adjust;

/* Formerly file-local in ieee80211_sta.o, shared across per-function files */
uint8_t s_disconnect_evt_pending;
uint8_t s_pending_disconnect_evt[sizeof(struct wifi_event_sta_disconnected)];
