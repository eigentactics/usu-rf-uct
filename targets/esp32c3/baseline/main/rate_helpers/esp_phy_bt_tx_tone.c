/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_tx_tone(void);

uint32_t esp_phy_bt_tx_tone(void)
{
    return bt_tx_tone();
}
