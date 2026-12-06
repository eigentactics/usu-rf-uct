/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void pp_post(uint32_t, uint32_t);

void wdev_process_tsf_timer(uint32_t timer)
{
    pp_post(27u, timer);
}
