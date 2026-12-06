/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_init_ps_type;
extern uint32_t s_sta_cnx_times;

uint32_t mesh_sta_auth_expire_time(void)
{
    if (*(const unsigned char *)&g_mesh_is_root != 0)
        return 1000u;

    uint32_t expiration = g_mesh_init_ps_type == 0 ? 1200u : 1500u;
    uint32_t attempts = s_sta_cnx_times;

    /* The original compares the attempt count as a signed 32-bit value. */
    if (attempts > 3u && attempts <= INT32_MAX)
        expiration += (attempts - 3u) * 500u;

    return expiration;
}
