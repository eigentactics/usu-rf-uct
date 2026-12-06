/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"

int wifi_nvs_validate_lr_info(void)
{
    volatile struct wifi_nvs *nvs = g_wifi_nvs;

    /* Migrate the shared "lorate" setting to per-interface sta/ap.lowrate. */
    if (nvs->lorate == 1 && nvs->ap_lowrate == 0 && nvs->sta_lowrate == 0) {
        nvs->sta_lowrate = 1;
        nvs->ap_lowrate = 1;
        nvs->lorate = 0;
    }

    return 0;
}
