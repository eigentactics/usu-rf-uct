/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t tx_msg_id2str(uint32_t id)
{
    static const char max_name[] = "max";
    static const char *const names[] = {
        "up be",
        "down",
        "down be",
        "toSelf",
        "toDS",
        "mgmt",
        "xon request",
        "xon response",
        "bcast",
        "ctx max",
        "ps tx",
        "ps xon",
        "tx ps active",
        "xon ps active",
        max_name,
        "stop",
        "flush upQ"
    };

    return (uint32_t)(uintptr_t)(id <= 16u ? names[id] : max_name);
}
