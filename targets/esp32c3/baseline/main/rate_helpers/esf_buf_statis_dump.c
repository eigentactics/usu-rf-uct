/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/esf_buf.h"
#include "pp/lmac.h"

extern void wifi_log(int, int, int, const char *, ...);

void esf_buf_statis_dump(void)
{
    wifi_log(1, 1024, 3, " BUFFER:");
    wifi_log(1, 1024, 3, " %-2s %-3s %-5s %-11s %-10s %-8s %-8s",
             "t", "max", "alloc", "total_alloc", "total_free",
             "fail_fc", "fail_oom");

    for (size_t type = 1; type < ESF_BUF_TYPE_COUNT; ++type) {
        const struct lmac_eb_cnt *cnt = &g_lmac_cnt.eb[type];
        const struct esf_buf_list_desc *list = &g_eb_list_desc[type];

        wifi_log(1, 1024, 3, " %-2d %-3u %-5u %-11u %-10u %-8u %-8u",
                 (unsigned)list->type, (unsigned)list->max,
                 (unsigned)list->alloc, (unsigned)cnt->total_alloc,
                 (unsigned)cnt->total_free, (unsigned)cnt->fail_fc,
                 (unsigned)cnt->fail_oom);
    }
}
