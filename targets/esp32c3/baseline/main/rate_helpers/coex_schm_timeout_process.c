/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* Phase timer callback armed by coex_schm_init(). */
void coex_schm_timeout_process(void *arg)
{
    (void)arg;
    coex_schm_change_phase(0);
}
