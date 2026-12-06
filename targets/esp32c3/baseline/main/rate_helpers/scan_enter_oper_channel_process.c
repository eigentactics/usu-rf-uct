/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void scan_enter_oper_channel_handler(uint32_t, uint32_t);
extern int scan_pm_offchan(void (*)(uint32_t, uint32_t));

void scan_enter_oper_channel_process(uint32_t arg)
{
    if ((g_scan->ss_state & NET80211_SCAN_SS_RUNNING) == 0)
        return;

    uint32_t mac_timer = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    wifi_log(1u, 8u, 5u, "oper_channel: arg=%p time=%d",
             (unsigned long)arg, (unsigned long)mac_timer);
    (void)scan_pm_offchan(scan_enter_oper_channel_handler);
}
