/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void reset_cs_thres(void);

int wifi_set_dynamic_cs_process(void *arg)
{
    const uint8_t *ap = g_ic.ap_vif;
    const uint8_t enable = ((const uint8_t *)arg)[8];
    if ((ap != NULL && (ap[321] & 1u) != 0) || g_ic.promiscuous == 1) {
        wifi_log(1, 2, 1, "ioctl: dynamic CS algorithm only work for STA!");
        return -1;
    }
    if (enable != 0) {
        wifi_log(1, 2, 3, "ioctl: enable dynamic CS algorithm");
        g_ic.dynamic_cs_enabled = 1;
    } else {
        reset_cs_thres();
        g_ic.dynamic_cs_enabled = 0;
        wifi_log(1, 2, 3, "ioctl: disable dynamic CS algorithm");
    }
    return 0;
}
