/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

struct trc *rc_get_trc_default(uint8_t ifx)
{
    switch (ifx) {
    case 0:   /* WIFI_IF_STA */
        return g_per_conn_trc[TRC_DEFAULT_STA];
    case 1:   /* WIFI_IF_AP */
        return g_per_conn_trc[TRC_DEFAULT_AP];
    default:
        return NULL;
    }
}
