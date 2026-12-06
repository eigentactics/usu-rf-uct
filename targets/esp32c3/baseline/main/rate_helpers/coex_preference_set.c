/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* coex_prefer_t is accepted and ignored on this target. */
int coex_preference_set(uint32_t prefer)
{
    (void)prefer;
    return ESP_OK;
}
