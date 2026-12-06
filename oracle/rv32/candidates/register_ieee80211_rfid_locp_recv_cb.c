/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];

typedef uint32_t alias_uint32_t __attribute__((__may_alias__));

int register_ieee80211_rfid_locp_recv_cb(void *cb)
{
    if (cb == 0)
        return -1;

    *(alias_uint32_t *)(g_ic + 0x1c4) = (uint32_t)(uintptr_t)cb;
    return 0;
}
