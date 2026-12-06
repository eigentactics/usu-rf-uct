/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t rwip_rf[];

typedef void *(*rf_get_config_fn)(void *, uint32_t);
typedef const int8_t *rf_power_table_ptr __attribute__((__may_alias__));

uint32_t r_rf_txpwr_cs_get_hack(void *power_arg, uint32_t mode)
{
    rf_get_config_fn get_config = (rf_get_config_fn)r_modules_funcs_p[240];
    const uint8_t *config = get_config(power_arg, mode);
    const volatile uint8_t *rf = rwip_rf;
    uint32_t first = rf[48];
    uint32_t last = rf[49];
    const volatile int8_t *table =
        *(const volatile rf_power_table_ptr *)(config + 8);
    int32_t requested = (int32_t)(uintptr_t)power_arg;
    uint32_t index = first;
    int32_t power;

    for (;;) {
        power = table[index];
        if (index > last || power >= requested)
            break;
        index = (uint8_t)(index + 1u);
    }

    if (power != requested && mode == 0 && index > first)
        index = (uint8_t)(index - 1u);

    return index;
}
