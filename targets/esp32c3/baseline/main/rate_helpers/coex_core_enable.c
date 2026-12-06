/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_enable(void)
{
    if (coex_core_lock() != ESP_OK)
        return ESP_FAIL;

    coex_enabled_ref++;
    if (coex_enabled_ref <= 1) {
        coex_core_unlock_isra_0();
        return ESP_OK;
    }

    coex_env.status = 1;
    coex_core_unlock_isra_0();

    if (coex_env.start_cb != NULL)
        coex_env.start_cb();

    return ESP_OK;
}
