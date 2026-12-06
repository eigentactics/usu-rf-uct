/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
int wifi_ant_to_ant_type(int ant)
{
    if (ant == 0)
        return 0;
    if (ant == 1)
        return 1;
    return 2;
}
