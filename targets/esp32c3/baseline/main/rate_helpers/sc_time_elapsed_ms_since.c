/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sc_os_get_time_ms(void);

uint32_t sc_time_elapsed_ms_since(uint32_t since)
{
    return sc_os_get_time_ms() - since;
}
