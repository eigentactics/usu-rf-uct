/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rftest_init(void);

uint32_t esp_phy_rftest_init(void)
{
    return rftest_init();
}
