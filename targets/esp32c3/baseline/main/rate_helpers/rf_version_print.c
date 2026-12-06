/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_version_print(void);
extern void bt_version_print(void);
extern uint32_t esp_origin_mac(void);

uint32_t rf_version_print(void)
{
    phy_version_print();
    bt_version_print();
    return esp_origin_mac();
}
