/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wDev_remove_KeyEntry(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t ic_del_key(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    return wDev_remove_KeyEntry(a, b, c, d);
}
