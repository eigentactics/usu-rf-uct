/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail tail-calls bt_tx_tone with a0-a2 untouched, and the callee reads all of them, so the
 * arguments are declared and passed (argfix batch, 2026-12-17); it still compiles to a bare tail call. */
extern uint32_t bt_tx_tone(uint32_t, uint32_t, uint32_t);

uint32_t esp_phy_bt_tx_tone(uint32_t a0, uint32_t a1, uint32_t a2)
{
    return bt_tx_tone(a0, a1, a2);
}
