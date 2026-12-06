/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t hal_clear_sta_tsf_active_state(void);

uint32_t pm_clear_wakeup_signal(void)
{
    return hal_clear_sta_tsf_active_state();
}
