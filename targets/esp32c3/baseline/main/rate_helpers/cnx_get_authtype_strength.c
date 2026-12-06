/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int8_t cnx_get_authtype_strength(uint32_t auth_type)
{
    static const int8_t strength[18] = {
        0, 1, 2, 4, 4, 6, 7, 7, 5, 3, 9, -1, -1, 7, 8, 8, 5, -1
    };

    if (auth_type > 17u)
        return -1;

    return strength[auth_type];
}
