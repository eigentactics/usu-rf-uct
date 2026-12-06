/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_wifi_register_update_lpclk_callback(coex_set_lpclk_source_callback_t callback)
{
    s_set_lpclk_source_cb = callback;
}
