/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

const char *WIFI_MESH_EVENT = "WIFI_MESH_EVENT";
const char *g_wifi_coex_basic_md5 = "6691b5d";
const char *g_esp_wifi_he_md5 = "6253add";
const char *g_wifi_he_type_md5 = "47fd1b7";
const char *g_esp_wifi_md5 = "0aa0741";
const char *g_wifi_types_native_md5 = "7933619";
const char *g_wifi_types_generic_md5 = "ce89514";
const char *g_wifi_type_md5 = "56b5fed";
const char *g_wifi_crypto_funcs_md5 = "233f839";
const char *g_wifi_osi_funcs_md5 = "25e898e";

uint32_t g_wifi_event_mask = 1U;
void *s_wifi_api_lock = 0;
uint8_t s_wifi_stop_in_progress = 0;

int s_wifi_init_state = 1;
uint8_t s_net80211_data_init = 0;
uint8_t ieee80211_api_old_scan_id = 0;
uint16_t s_mesh_fetch_num = 0;
void *s_mesh_sort_bss = 0;
uint16_t s_mesh_sort_num = 0;
void *ieee80211_api_sort_bss = 0;
uint32_t ieee80211_api_token = 0;
