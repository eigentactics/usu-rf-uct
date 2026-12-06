/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* level1..3 are esp_coex_pti_level_t (esp_coexist.h). */
int esp_coex_external_set(uint32_t level1, uint32_t level2, uint32_t level3)
{
    return ic_set_extern_coex(level1, level2, level3);
}
