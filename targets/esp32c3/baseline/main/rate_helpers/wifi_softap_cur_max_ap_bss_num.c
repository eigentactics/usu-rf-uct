/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"

extern uint8_t *wifi_softap_cur_max_ap_bss_num_nvs __asm__("g_wifi_nvs");

uint32_t wifi_softap_cur_max_ap_bss_num(void)
{
    return (uint32_t)wifi_softap_cur_max_ap_bss_num_nvs[
               offsetof(struct wifi_nvs, ap_max_conn)] + 1u;
}
