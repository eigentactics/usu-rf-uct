/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

/* rc11GSchedTbl[7]: the 6 Mbit/s entry. */
struct rc_sched *rc_get_G6M_sched(void)
{
    return &rc11GSchedTbl[7];
}
