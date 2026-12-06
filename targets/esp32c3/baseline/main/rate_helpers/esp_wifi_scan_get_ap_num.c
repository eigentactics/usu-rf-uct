/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"

extern uint8_t wifi_scan_get_ap_num_ic[] __asm__("g_ic");
extern int wifi_init_completed(void);
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern uint16_t scan_get_apnum(void);
extern void wifi_log(int, int, int, const char *, ...);

int esp_wifi_scan_get_ap_num(uint16_t *number)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (wifi_scan_get_ap_num_ic[
            offsetof(struct ieee80211com, init_state)] <= 1)
        return 0x3002;

    if (!number)
        return 0x102;

    wifi_api_lock();
    *number = scan_get_apnum();
    wifi_api_unlock();

    wifi_log(1, 11, 5, "get ap num=%d", (int)*number);
    return 0;
}
