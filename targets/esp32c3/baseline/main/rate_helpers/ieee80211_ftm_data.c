/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void *s_ftm_initiator;
void *ftm_resp_ctx[3];
int32_t g_t1_offset_psec;
void *g_ftm_report_data;
uint8_t g_ftm_report_num_entries;
uint8_t ftmr_timer[20];
uint8_t ftm_req_expiry_timer[20];

/*
 * No est_PHY_{INIT,RESP}_FTM_COMP_* here. Retail ieee80211_ftm.o leaves them undefined, so
 * the link pulls ESP-IDF's esp_wifi/src/ftm_load_calibration.c (the calibrated PHY delays,
 * about 450 ticks). A C definition of them, even a weak zero, stops the linker from pulling
 * that member: ftm_get_phy_comp() then returned 0, every t3 lost its compensation and
 * ftm_parse_data() rejected every reading (fixtures/ftm-fix-01).
 */
