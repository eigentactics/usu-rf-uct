/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ftm.h"

/*
 * esp_wifi_ftm_resp_set_offset(): store the round-trip time of offset_cm,
 * offset_cm * 1000 / 15 pSec, which ftm_record_t1t4_cb() adds to t1.
 */
int ftm_responder_set_offset(int32_t offset_cm)
{
    uint32_t product = (uint32_t)offset_cm * UINT32_C(1000);
    int32_t signed_product = product <= (uint32_t)INT32_MAX
        ? (int32_t)product
        : -1 - (int32_t)(UINT32_MAX - product);

    g_t1_offset_psec = signed_product / 15;
    return 0;
}
