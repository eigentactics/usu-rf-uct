/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_btdm_env[12];

uint32_t coex_schm_disable_flag_get(void *arg)
{
    uintptr_t index = (uintptr_t)arg;

    if (index > 6u)
        return 0;

    return coex_schm_btdm_env[index];
}
