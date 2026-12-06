/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

extern const char *esp_coex_rom_version_get(void);

/* ROM coexist entry points; only their addresses are stored. */
extern void coex_core_ble_conn_dyn_prio_get(void);

int coex_rom_osi_funcs_init(void)
{
    coexist_printf("coexist rom version %s\n", esp_coex_rom_version_get());
    coex_rom_data_init();

    if (coexist_funcs != NULL)
        return ESP_OK;

    coexist_funcs = g_coa_funcs_p->_malloc_internal(sizeof *coexist_funcs);
    if (coexist_funcs == NULL) {
        coexist_printf("[%u] No memory to allocate coexist osi funcs\n", COEX_LOG_TIME());
        return ESP_ERR_NO_MEM;
    }

    coexist_funcs->core_pti_get = (void *)coex_core_pti_get;
    coexist_funcs->core_timer_idx_get = (void *)coex_core_timer_idx_get;
    coexist_funcs->core_request = (void *)coex_core_request;
    coexist_funcs->core_release = (void *)coex_core_release;
    coexist_funcs->core_ble_conn_dyn_prio_get = (void *)coex_core_ble_conn_dyn_prio_get;
    coexist_funcs->core_event_duration_get = (void *)coex_core_event_duration_get;
    coexist_funcs->core_status_get = (void *)coex_core_status_get;
    coexist_funcs->hw_timer_set = (void *)coex_hw_timer_set;
    coexist_funcs->hw_timer_enable = (void *)coex_hw_timer_enable;
    coexist_funcs->hw_timer_disable = (void *)coex_hw_timer_disable;
    coexist_funcs->schm_lock = (void *)coex_schm_lock;
    coexist_funcs->schm_unlock = (void *)coex_schm_unlock;
    return ESP_OK;
}
