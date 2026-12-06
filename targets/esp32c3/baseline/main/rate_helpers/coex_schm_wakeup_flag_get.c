/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_btdm_env[12];

uint32_t coex_schm_wakeup_flag_get(void)
{
    return coex_schm_btdm_env[7];
}
