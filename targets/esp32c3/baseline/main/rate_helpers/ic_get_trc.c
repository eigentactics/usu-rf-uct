/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *rc_get_trc_by_index(uint32_t, uint32_t);

uint32_t ic_get_trc(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    (void)a2;
    (void)a3;
    return (uint32_t)(uintptr_t)rc_get_trc_by_index(a0, a1);
}
