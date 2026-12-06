/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

/* rc11BSchedTbl[3]: the 1 Mbit/s entry. */
struct rc_sched *rc_get_default_sched(void)
{
    return &rc11BSchedTbl[3];
}
