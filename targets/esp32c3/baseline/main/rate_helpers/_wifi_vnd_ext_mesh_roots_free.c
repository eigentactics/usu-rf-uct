/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wifi_vnd_ext_mesh_roots_free_part_0(uint32_t)
    __asm__("_wifi_vnd_ext_mesh_roots_free.part.0");

uint32_t _wifi_vnd_ext_mesh_roots_free(uint32_t index)
{
    if (index > 3u)
        return index;

    return wifi_vnd_ext_mesh_roots_free_part_0(index);
}
