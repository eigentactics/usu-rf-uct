/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tx_state_set(uint32_t state);

uint32_t esp_tx_state_out(void)
{
    return tx_state_set(1u);
}
