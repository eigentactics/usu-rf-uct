/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wdev_ftm_set_callbacks(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t ic_register_ftm_callbacks(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    return wdev_ftm_set_callbacks(a, b, c, d);
}
