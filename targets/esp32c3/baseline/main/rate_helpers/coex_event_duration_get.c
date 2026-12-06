/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_event_duration_get(uint32_t event, uint32_t *duration)
{
    return coex_core_event_duration_get(event, duration);
}
