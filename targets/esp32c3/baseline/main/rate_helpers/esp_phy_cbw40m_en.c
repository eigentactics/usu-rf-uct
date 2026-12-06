/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t cbw40m_en(void);

uint32_t esp_phy_cbw40m_en(void)
{
    return cbw40m_en();
}
