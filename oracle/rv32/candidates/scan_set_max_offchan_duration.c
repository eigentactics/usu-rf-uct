/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_current_max_scan_duration;

void scan_set_max_offchan_duration(uint32_t duration)
{
    if (duration <= UINT32_C(4500)) {
        s_current_max_scan_duration = duration;
    }
}
