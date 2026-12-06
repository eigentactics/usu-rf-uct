/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#pragma GCC push_options
#pragma GCC optimize("no-tree-switch-conversion,no-jump-tables")
const char *path_event(int event)
{
    switch (event) {
    case 0:
        return "Path Needed";
    case 1:
        return "Path Not Needed";
    case 2:
        return "Power Up Executed";
    case 3:
        return "Path Discovery Succeeded";
    case 4:
        return "Path Discovery Failed";
    case 5:
        return "Path Validation Started";
    case 6:
        return "Path Validation Succeeded";
    case 7:
        return "Path Validation Failed";
    case 8:
        return "Path Removed";
    case 9:
        return "Path Solicited";
    case 10:
        return "Path Monitoring Started";
    case 11:
        return "Event Empty (fsm init)";
    default:
        return "Unknown Event";
    }
}
#pragma GCC pop_options
