/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/trc.h"

extern void rcBuildIndex(struct rc_sched *, uint8_t);

void rcAttach(void)
{
    memset(trc_ctl.ifx_mask, 0, 2 * sizeof trc_ctl.ifx_mask[0]);
    memset(&trc_ctl.active_mask, 0, sizeof trc_ctl.active_mask);
    rcBuildIndex(rc11NSchedTbl, 14);
    rcBuildIndex(rcP2P11NSchedTbl, 10);
    rcBuildIndex(rc11GSchedTbl, 13);
    rcBuildIndex(rcP2P11GSchedTbl, 8);
    rcBuildIndex(rc11BSchedTbl, 6);
    rcBuildIndex(rcLoRaSchedTbl, 2);
}
