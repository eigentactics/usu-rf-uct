/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tx_contin_en(void);

uint32_t esp_phy_tx_contin_en(void)
{
    return tx_contin_en();
}
