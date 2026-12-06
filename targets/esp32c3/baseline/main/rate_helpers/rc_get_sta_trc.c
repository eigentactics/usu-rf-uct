/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern int __ctzsi2(uint32_t);

/* The interface's only connection, or NULL unless exactly one is enabled. */
struct trc *rc_get_sta_trc(uint8_t ifx)
{
    uint32_t mask = trc_ctl.ifx_mask[ifx];

    if (mask == 0 || (mask & (mask - 1u)) != 0)
        return NULL;
    return g_per_conn_trc[__ctzsi2(mask)];
}
