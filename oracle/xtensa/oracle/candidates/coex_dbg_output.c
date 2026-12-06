/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 *
 * S3 source: the C3 reconstruction targets/esp32c3/baseline/main/rate_helpers/coex_dbg_output.c with
 * one change only: the static s_coex_gpio_debug_cb is named by its S3 section alias dram1_2 (the
 * target's c3_names), so it links against the retail member's .data on the S3 oracle.
 */
#include "../../../../targets/esp32c3/baseline/main/rate_helpers/coexist/coexist.h"

#define s_coex_gpio_debug_cb dram1_2
extern coex_gpio_debug_cb_t s_coex_gpio_debug_cb;

__attribute__((section(".iram1.3")))
void coex_dbg_output(uint32_t event, uint32_t sig)
{
    if (s_coex_gpio_debug_cb != NULL)
        s_coex_gpio_debug_cb((int)event, (int)sig);
}
