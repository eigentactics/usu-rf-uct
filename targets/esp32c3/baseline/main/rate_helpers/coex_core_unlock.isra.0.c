/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_core_unlock_isra_0(void)
{
    int32_t wake = 0;

    if (coex_env.semphr == NULL)
        return;

    if (g_coa_funcs_p->_is_in_isr()) {
        g_coa_funcs_p->_semphr_give_from_isr(coex_env.semphr, &wake);
        if (wake)
            g_coa_funcs_p->_task_yield_from_isr();
    } else {
        g_coa_funcs_p->_semphr_give(coex_env.semphr);
    }
}
