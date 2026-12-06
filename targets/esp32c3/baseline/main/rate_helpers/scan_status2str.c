/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t scan_status2str(uint32_t status)
{
    static const char *const names[] = {
        "success", "fail", "pending", "busy", "cancel"
    };

    return (uint32_t)(uintptr_t)(status < 5u ? names[status] : "unknown");
}
