/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_lock(void)
{
    if (coex_schm_env.semphr == NULL)
        return ESP_ERR_INVALID_STATE;

    return g_coa_funcs_p->_semphr_take(coex_schm_env.semphr, COEX_ADAPTER_FUNCS_TIME_BLOCKING) == 1
           ? ESP_OK : ESP_FAIL;
}
