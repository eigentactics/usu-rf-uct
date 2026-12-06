/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void rcBuildIndex(struct rc_sched *table, uint8_t count)
{
    uint8_t index = 0;

    /* A zero count runs all 256 iterations before the index wraps. */
    do {
        table[index].index = index;
        index = (uint8_t)(index + 1u);
    } while (index != count);
}
