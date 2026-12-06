/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

/* -1 unless exactly one connection is enabled; then whether it is not on
   the station interface. */
int rc_only_sta_trc(void)
{
    uint32_t mask = trc_ctl.active_mask;

    if (mask == 0 || (mask & (mask - UINT32_C(1))) != 0)
        return -1;
    return trc_ctl.ifx_mask[0] == 0;
}
