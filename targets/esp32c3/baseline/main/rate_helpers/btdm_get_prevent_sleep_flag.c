/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_get_prevent_sleep_flag_impl(void);

uint32_t btdm_get_prevent_sleep_flag(void)
{
    return btdm_get_prevent_sleep_flag_impl();
}
