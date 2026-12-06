/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

const char *proc2str(uint32_t proc)
{
    switch (proc) {
    case 0:
        return "Retrieve Capabilities procedure";
    case 1:
        return "Transfer BLOB procedure";
    case 2:
        return "Send Block sub-procedure";
    case 3:
        return "Send Data sub-procedure";
    case 4:
        return "Determine Block Status procedure";
    case 5:
        return "Determine Transfer Status procedure";
    case 6:
        return "Cancel Transfer procedure";
    default:
        return "Unknown procedure";
    }
}
