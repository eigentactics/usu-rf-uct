/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_pti_get(uint32_t event, uint8_t *pti)
{
    return coex_core_pti_get(event, pti);
}
