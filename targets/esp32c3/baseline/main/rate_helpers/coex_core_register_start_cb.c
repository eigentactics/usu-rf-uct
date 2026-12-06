/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_register_start_cb(int (*cb)(void))
{
    int result = coex_core_lock();
    if (result != ESP_OK)
        return ESP_ERR_INVALID_STATE;

    coex_env.start_cb = cb;
    coex_core_unlock_isra_0();
    return result;
}
