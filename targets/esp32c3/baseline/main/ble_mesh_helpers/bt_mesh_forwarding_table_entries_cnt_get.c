/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "ble_mesh/df_cli_send.h"

int bt_mesh_forwarding_table_entries_cnt_get(void *common, uint16_t net_idx)
{
    return df_cli_net_idx_get(common, net_idx);
}
