/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/debug.h"

extern void wifi_log(int, int, int, const char *, ...);

void dbg_lmac_ps_statis_dump(void)
{
    const struct pm_ps_statis *const cnt = &g_pm_cnt;

    wifi_log(6, 0x80000, 3, "");
    wifi_log(6, 0x80000, 3, " Power save:");
    wifi_log(6, 0x80000, 3,
             " %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s %-8s",
             "tbtt", "beacon", "timset", "dtimset", "tbttdrm", "actto", "txwake", "null1",
             "null0", "bcndly", "sleep", "wake", "sleept", "waket", "totalt", "percent");

    const float percent = (float)cnt->sleept * 100.0f / (float)cnt->totalt;

    /* The three times are printed with %u, so only their low words. */
    wifi_log(6, 0x80000, 3,
             " %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-8u %-6.2f%%",
             (unsigned)cnt->tbtt, (unsigned)cnt->beacon, (unsigned)cnt->timset,
             (unsigned)cnt->dtimset, (unsigned)cnt->tbttdrm, (unsigned)cnt->actto,
             (unsigned)cnt->txwake, (unsigned)cnt->null1, (unsigned)cnt->null0,
             (unsigned)cnt->bcndly, (unsigned)cnt->sleep, (unsigned)cnt->wake,
             (unsigned)cnt->sleept, (unsigned)cnt->waket, (unsigned)cnt->totalt,
             (double)percent);
}
