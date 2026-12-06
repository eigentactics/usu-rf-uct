/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_tbtt_process(uint32_t);

uint32_t pm_on_tsf_timer(uint32_t flags)
{
    if ((flags & 0x100u) != 0u)
        return pm_tbtt_process(0u);

    return 0u;
}
