/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern int hostap_ht_operation_update(void *);

int wifi_softap_set_obss_overlap_process(uint8_t overlap)
{
    uint8_t *ap = g_ic.ap_vif;
    if (ap == 0 || g_ic.sigma_mode == 0)
        return -1;
    ap[557] = overlap;
    if (hostap_ht_operation_update(ap) > 0)
        g_ic.beacon_update_pending = 1;
    return 0;
}
