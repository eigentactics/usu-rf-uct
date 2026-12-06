/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_init_tx_descriptor(void);

uint32_t rw_bt_v9_init_tx_descriptor(void)
{
    return rw_init_tx_descriptor();
}
