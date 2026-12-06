/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];

void unregister_ieee80211_rfid_locp_recv_cb(void)
{
    typedef uint32_t alias_u32 __attribute__((__may_alias__));
    *(volatile alias_u32 *)(g_ic + 0x1c4) = 0;
}
