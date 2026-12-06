/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

/* Match the argument registers used by this RV32 call site. */
extern uint32_t beacon_crc_store_call(void *) __asm__("hal_beacon_ie_crc_get");
extern void ba_session_store_call(void *, void *, void *)
    __asm__("hal_ba_session_store");

void wdev_mac_special_reg_store(void)
{
    (void)beacon_crc_store_call(&wDevMacSleep.beacon_ie_crc);
    ba_session_store_call(wDevMacSleep.ba_session[0],
                          wDevMacSleep.ba_session[1],
                          wDevMacSleep.ba_session[2]);
}
