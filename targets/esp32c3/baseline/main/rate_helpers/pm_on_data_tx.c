/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_tx_data_process(void);

uint32_t pm_on_data_tx(void)
{
    return pm_tx_data_process();
}
