/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t idf_enable(void);

uint32_t esp_phy_rftest_config(void)
{
    return idf_enable();
}
