/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];

extern void _mesh_reset_window_open_time(uint32_t, uint32_t, uint32_t);
extern void _mesh_check_window_open_expire(uint32_t, uint32_t);

uint32_t _mesh_timer_process_gone(uint32_t arg)
{
    if (arg == 0)
        return 258;

    if ((wifi_vnd_ext_mesh_roots[24] & 1u) == 0)
        return UINT32_MAX;

    if (wifi_vnd_ext_mesh_roots[25] <= 4u &&
        (wifi_vnd_ext_mesh_roots[8] & 1u) != 0) {
        _mesh_reset_window_open_time(3u, 1u, 0x8d9u);
        return UINT32_MAX;
    }

    _mesh_check_window_open_expire(3u, arg);
    return 0;
}
