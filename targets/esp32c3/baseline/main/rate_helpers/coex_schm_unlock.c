/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_unlock(void)
{
    if (coex_schm_env.semphr == NULL)
        return ESP_ERR_INVALID_STATE;

    return g_coa_funcs_p->_semphr_give(coex_schm_env.semphr) == 1 ? ESP_OK : ESP_FAIL;
}
