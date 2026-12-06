/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void rc_disable_trc_by_interface(uint8_t ifx)
{
    uint32_t active = trc_ctl.active_mask;
    uint32_t mask = trc_ctl.ifx_mask[ifx];

    trc_ctl.ifx_mask[ifx] = 0;
    trc_ctl.active_mask = active ^ mask;
}
