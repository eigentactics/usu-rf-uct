/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t tx_cbw40m_en;
extern int phy_printf(const char *, ...);

uint32_t cbw40m_en(uint32_t value)
{
    tx_cbw40m_en = (uint8_t)value;
    return (uint32_t)phy_printf("cbw40m_en: %d\n", (int32_t)value);
}
