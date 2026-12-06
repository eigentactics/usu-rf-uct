/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void hal_beacon_ie_crc_set(uint32_t);

/* The original call supplies three pointers in a0, a1, and a2. */
extern void hal_ba_session_restore_abi(void *, void *, void *)
    __asm__("hal_ba_session_restore");

void wdev_mac_special_reg_load(void)
{
    uint32_t crc = wDevMacSleep.beacon_ie_crc;

    hal_beacon_ie_crc_set(crc);
    hal_ba_session_restore_abi(wDevMacSleep.ba_session[0],
                               wDevMacSleep.ba_session[1],
                               wDevMacSleep.ba_session[2]);
}
