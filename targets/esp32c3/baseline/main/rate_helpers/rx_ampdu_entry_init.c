/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rx_ampdu_entry_fresh(void);

uint32_t rx_ampdu_entry_init(void)
{
    return rx_ampdu_entry_fresh();
}
