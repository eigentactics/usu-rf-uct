/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_lock(void)
{
    int32_t wake = 0;
    int32_t taken;

    if (coex_env.semphr == NULL)
        return ESP_ERR_INVALID_STATE;

    if (g_coa_funcs_p->_is_in_isr()) {
        taken = g_coa_funcs_p->_semphr_take_from_isr(coex_env.semphr, &wake);
        if (wake)
            g_coa_funcs_p->_task_yield_from_isr();
    } else {
        taken = g_coa_funcs_p->_semphr_take(coex_env.semphr, COEX_ADAPTER_FUNCS_TIME_BLOCKING);
    }

    return taken == 1 ? ESP_OK : ESP_FAIL;
}
