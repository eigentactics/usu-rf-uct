/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

extern uint32_t s_total;
extern uint32_t s_t_old;
extern void wifi_log(int, int, int, const char *, ...);

/* Accumulate `amount` and log the total about every 8 s of MAC clock. */
void dbg_perf_throughput_cal(uint32_t amount)
{
    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t total = s_total + amount;
    uint32_t old = s_t_old;

    s_total = total;
    if ((uint32_t)(now - old) > 0x007a11ffu) {
        s_t_old = now;
        wifi_log(6, 1, 3, "%d", (unsigned int)total);
        s_total = 0;
    }
}
