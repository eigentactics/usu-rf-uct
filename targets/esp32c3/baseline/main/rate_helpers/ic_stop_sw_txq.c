/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);
extern uint32_t pp_stop_sw_txq(void);

int ic_stop_sw_txq(void)
{
    wifi_log(6, 1, 3, "stop sw txq");
    (void)pp_stop_sw_txq();
    return 0;
}
