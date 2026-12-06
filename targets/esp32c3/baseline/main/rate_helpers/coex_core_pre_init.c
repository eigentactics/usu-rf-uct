/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_pre_init(void)
{
    if (coex_env.semphr == NULL) {
        coex_env.semphr = g_coa_funcs_p->_semphr_create(1, 1);
        if (coex_env.semphr == NULL) {
            coexist_printf("[%u] CO: create semaphore error!\n", COEX_LOG_TIME());
            return ESP_ERR_NO_MEM;
        }
    }

    if (coex_schm_init() != ESP_OK) {
        coexist_printf("[%u] CO: init coex schm error!\n", COEX_LOG_TIME());
        g_coa_funcs_p->_semphr_delete(coex_env.semphr);
        return ESP_ERR_NO_MEM;
    }

    if (coex_core_lock() != ESP_OK)
        return ESP_FAIL;

    int result = coex_rom_osi_funcs_init();
    coex_core_unlock_isra_0();
    return result;
}
