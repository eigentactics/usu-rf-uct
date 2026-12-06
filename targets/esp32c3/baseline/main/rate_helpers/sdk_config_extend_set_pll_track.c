/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t sdk_config_extend_set_pll_track(uint32_t track)
{
    typedef uint8_t *(*pll_track_callback_t)(uint32_t);
    pll_track_callback_t callback = (pll_track_callback_t)r_plf_funcs_p[61];
    uint8_t *result = callback(track);
    *result = (uint8_t)track;
    return (uint32_t)(uintptr_t)result;
}
