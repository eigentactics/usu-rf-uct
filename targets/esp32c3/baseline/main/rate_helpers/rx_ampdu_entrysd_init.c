/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rx_ampdu_entrysd_fresh(void);

uint32_t rx_ampdu_entrysd_init(void)
{
    return rx_ampdu_entrysd_fresh();
}
