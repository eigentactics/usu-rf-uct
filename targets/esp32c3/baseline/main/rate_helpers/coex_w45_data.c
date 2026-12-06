/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* File-static globals from retired libcoexist.a members
 * (coexist_core.o, coexist_api.o, coexist_dbg.o, external_coex.o).
 */
uint8_t coex_enabled_ref = 0;
coex_set_lpclk_source_callback_t s_set_lpclk_source_cb = 0;
coex_gpio_debug_cb_t s_coex_gpio_debug_cb = 0;
uint32_t g_external_coex_wire_type = 0;
