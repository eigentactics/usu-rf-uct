/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;

uint32_t r_bt_rf_coex_per_adv_dynamic_pti_en_get(void)
{
    const unsigned char *cfg = bt_rf_coex_cfg_p;

    if (cfg == 0)
        return 0;

    return *(const volatile uint32_t *)(cfg + 56) != 0;
}
