/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_coex_go_to_sleep(uint32_t);

uint32_t pm_coex_slice_timeout_process(void)
{
    return pm_coex_go_to_sleep(1u);
}
