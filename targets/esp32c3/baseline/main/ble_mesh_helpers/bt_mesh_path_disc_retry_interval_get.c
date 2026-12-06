/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *df_srv;

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint16_t bt_mesh_path_disc_retry_interval_get(void)
{
    if (df_srv == 0) {
        return 300;
    }
    return *(const alias_u16 *)(df_srv + 18);
}
