/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_init(void);
extern uint32_t module_test_func_local(void);

uint32_t esp_en_retest(void)
{
    phy_init();
    return module_test_func_local();
}
