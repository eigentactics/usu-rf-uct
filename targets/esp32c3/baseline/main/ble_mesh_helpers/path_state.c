/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#pragma GCC push_options
#pragma GCC optimize("no-tree-switch-conversion,no-jump-tables")
const char *path_state(int state)
{
    switch (state) {
    case 0:
        return "Path Initial";
    case 1:
        return "Path Power Up";
    case 2:
        return "Path Discovery";
    case 3:
        return "Path In Use";
    case 4:
        return "Path Validation";
    case 5:
        return "Path Monitoring";
    case 6:
        return "Path Discovery Retry Wait";
    case 7:
        return "Path Final";
    default:
        return "Unknown State";
    }
}
#pragma GCC pop_options
