/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;

uint32_t mesh_mutex_unlock(uint32_t mutex)
{
    if (mutex == 0)
        return 0;

    return ((uint32_t (*)(uint32_t))g_osi_funcs_p[22])(mutex);
}
