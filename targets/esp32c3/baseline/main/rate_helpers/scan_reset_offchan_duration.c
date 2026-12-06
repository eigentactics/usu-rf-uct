/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_current_channel_duration;
extern uint32_t s_current_max_scan_duration;
extern uint32_t s_current_scan_duration;
extern uint32_t s_max_scan_duration;

void scan_reset_offchan_duration(void)
{
    s_current_scan_duration = 0;
    uint32_t duration = s_current_max_scan_duration;
    s_max_scan_duration = duration != 0 ? duration : 120u;
    s_current_channel_duration = 0;
}
