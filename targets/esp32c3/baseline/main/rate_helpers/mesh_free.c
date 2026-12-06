/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;

uint32_t mesh_free(uint32_t value)
{
    if (value == 0)
        return 0;

    return ((uint32_t (*)(uint32_t))g_osi_funcs_p[44])(value);
}
