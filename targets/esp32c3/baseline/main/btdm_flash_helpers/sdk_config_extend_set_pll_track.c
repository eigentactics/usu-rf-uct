/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this reference to sdk_config.o's original .LANCHOR0 storage.
 * If the anchor is local, expose it under this name when linking the
 * replacement; a new object would not preserve the original memory effect.
 */
extern volatile uint8_t pll_track_storage __asm__("w59_sdk_config_LANCHOR0");

uint32_t sdk_config_extend_set_pll_track(uint32_t value)
{
    pll_track_storage = (uint8_t)value;
    return value; /* The original returns with a0 unchanged. */
}
