/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "pp/debug.h"

void dbg_lmac_ps_statis_reset(void)
{
    memset(&g_pm_cnt, 0, sizeof g_pm_cnt);
}
