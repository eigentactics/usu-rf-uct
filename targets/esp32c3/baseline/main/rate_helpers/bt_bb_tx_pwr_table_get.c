/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_bb_get_tx_pwr_table(uint32_t *);

void bt_bb_tx_pwr_table_get(uint32_t *table)
{
    bt_bb_get_tx_pwr_table(table);
}
