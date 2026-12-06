/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_hli_null_funcs[];

uint32_t btdm_hli_get_null_funcs(void)
{
    return (uint32_t)(uintptr_t)s_hli_null_funcs;
}
