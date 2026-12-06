/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;
extern void **r_plf_funcs_p;

typedef uint32_t coex_word_t __attribute__((__may_alias__));
typedef const unsigned char *(*plf_get_config_fn)(void);

uint32_t r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack(void)
{
    const unsigned char *cfg = bt_rf_coex_cfg_p;

    if (cfg == 0 || *(const coex_word_t *)(cfg + 68) == 0)
        return 0;

    plf_get_config_fn get_config = (plf_get_config_fn)r_plf_funcs_p[60];
    return get_config()[10] == 1;
}
