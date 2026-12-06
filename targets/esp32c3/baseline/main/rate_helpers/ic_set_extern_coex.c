/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* PTI for an esp_coex_pti_level_t (EXTERN_COEX_PTI_MID = 0, EXTERN_COEX_PTI_HIGH = 1). */
static uint32_t extern_pti(uint32_t level)
{
    return level == 1 ? 15 : level == 0 ? 11 : 3;
}

int ic_set_extern_coex(uint32_t level1, uint32_t level2, uint32_t level3)
{
    (void)level1;

    coex_core_enable();
    coex_schm_status_bit_set(COEX_SCHM_ST_TYPE_EXTERNAL_COEX, 1);

    uint32_t pti2 = extern_pti(level2);
    uint32_t pti3 = extern_pti(level3);
    hal_set_extern_coex_gpio(7);
    hal_set_extern_pti(3, pti2, pti3, 0, 0, 0);
    hal_enable_extern_coex();
    return ESP_OK;
}
