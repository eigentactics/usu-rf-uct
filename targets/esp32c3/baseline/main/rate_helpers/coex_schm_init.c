/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

extern const struct coex_schm_scheme coex_schm_all_default;

int coex_schm_init(void)
{
    if (coex_schm_env.semphr == NULL) {
        coex_schm_env.semphr = g_coa_funcs_p->_semphr_create(1, 1);
        if (coex_schm_env.semphr == NULL) {
            coexist_printf("[%u] CO: create schm semaphore error!\n", COEX_LOG_TIME());
            return ESP_ERR_NO_MEM;
        }
    }

    coex_schm_env.scheme = &coex_schm_all_default;
    g_coa_funcs_p->_timer_setfn(coex_schm_env.timer, (void *)coex_schm_timeout_process, NULL);
    return ESP_OK;
}
