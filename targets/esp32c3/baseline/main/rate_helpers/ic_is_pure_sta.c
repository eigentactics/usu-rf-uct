/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"

uint32_t ic_is_pure_sta(uint32_t index)
{
    const struct ic_if_ctrl *entry = &if_ctrl[index];

    if (entry->type == 1u)
        return 0u;

    return (entry->no_11b_rate ^ 1u) & 1u;
}
