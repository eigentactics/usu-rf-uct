/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t tx_state_id2str(uint32_t state)
{
    static const char *const names[] = {
        "new",
        "success",
        "src exceed",
        "lrc exceed",
        "discard",
        "ap rpt",
        "timeout",
        "disconnect",
        "fail",
        "max"
    };

    return (uint32_t)(uintptr_t)(
        state < sizeof names / sizeof names[0] ? names[state] : "unknown"
    );
}
