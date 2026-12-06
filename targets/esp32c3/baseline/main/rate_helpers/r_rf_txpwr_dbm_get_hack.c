/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern void **r_modules_funcs_p;

typedef void *(*rf_module_fn)(void *);
typedef uint32_t rf_word_t __attribute__((__may_alias__));

__attribute__((section(C3_BTDM_SECTION(".iram1.1", ".text.r_rf_txpwr_dbm_get_hack"))))
uint32_t r_rf_txpwr_dbm_get_hack(void *arg)
{
    rf_module_fn get_config = (rf_module_fn)r_modules_funcs_p[240];
    void *config = get_config(arg);
    uint32_t table_addr = *(const rf_word_t *)((uintptr_t)config + 8u);

    return *(const uint8_t *)((uintptr_t)table_addr + (uintptr_t)arg);
}
