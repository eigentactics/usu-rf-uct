/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_update_lpclk_interval(void)
{
    if (s_set_lpclk_source_cb != NULL)
        s_set_lpclk_source_cb();
}
