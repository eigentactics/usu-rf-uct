/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_pti_set(uint32_t event, uint32_t pti)
{
    if (event > COEX_EVENT_MAX || pti > COEX_PTI_MAX)
        return ESP_ERR_INVALID_ARG;

    coex_pti_tab[event] = (uint8_t)pti;
    return ESP_OK;
}
