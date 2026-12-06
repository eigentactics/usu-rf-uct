/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_rf_coex_cfg {
    unsigned char reserved[52];
    uint32_t ext_adv_dynamic_pti_en;
};

extern const volatile struct bt_rf_coex_cfg *volatile bt_rf_coex_cfg_p;

int r_bt_rf_coex_ext_adv_dynamic_pti_en_get(void)
{
    const volatile struct bt_rf_coex_cfg *cfg = bt_rf_coex_cfg_p;

    return cfg != NULL && cfg->ext_adv_dynamic_pti_en != 0;
}
