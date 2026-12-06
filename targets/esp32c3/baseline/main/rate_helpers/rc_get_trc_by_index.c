/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

/* The connection's trc if that index is enabled, else the interface default.
   Index 0 on the AP interface always means the default. */
struct trc *rc_get_trc_by_index(uint8_t ifx, uint8_t index)
{
    unsigned int fallback;

    if (ifx == 0) {
        fallback = TRC_DEFAULT_STA;
    } else if (ifx == 1) {
        fallback = TRC_DEFAULT_AP;
        if (index == 0)
            return g_per_conn_trc[fallback];
    } else {
        return NULL;
    }
    /* RV32 uses only the low five bits of the shift count. */
    if ((trc_ctl.active_mask >> (index & 31u)) & 1u)
        return g_per_conn_trc[index];
    return g_per_conn_trc[fallback];
}
