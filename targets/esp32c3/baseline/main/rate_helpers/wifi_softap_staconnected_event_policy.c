/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t join_deny_flag;

int wifi_softap_staconnected_event_policy(int policy)
{
    if (policy == 1) {
        join_deny_flag |= 0x04u;
    } else if (policy == 0) {
        join_deny_flag &= 0xFBu;
    } else {
        return 0;
    }

    return 1;
}
