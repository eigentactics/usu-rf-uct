/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_disable(void)
{
    if (coex_core_lock() != ESP_OK)
        return ESP_FAIL;

    coex_enabled_ref--;
    if (coex_enabled_ref == 1)
        coex_env.status = 0;

    coex_core_unlock_isra_0();
    return ESP_OK;
}
