/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;

typedef uint32_t coex_word_t __attribute__((__may_alias__));

uint32_t r_bt_rf_coex_pti_table_get(uint32_t index)
{
    if (index > 1u)
        return 0;

    const unsigned char *cfg = bt_rf_coex_cfg_p;
    if (cfg == 0)
        return 0;

    return *(const coex_word_t *)(cfg + 72u + 4u * index);
}
