/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_cal_print(void);
extern uint32_t esp_origin_mac(void);

uint32_t module_test_cal_print(void)
{
    phy_cal_print();
    return esp_origin_mac();
}
