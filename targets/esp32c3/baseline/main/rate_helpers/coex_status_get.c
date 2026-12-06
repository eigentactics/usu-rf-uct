/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/*
 * Core status, or 0 when no scheme status bit outside `bitmap`
 * (COEX_STATUS_GET_*_BITMAP) is set.
 */
uint32_t coex_status_get(uint8_t bitmap)
{
    if ((coex_schm_status_bitmap_get() & ~(uint32_t)bitmap) == 0)
        return 0;

    return coex_core_status_get();
}
