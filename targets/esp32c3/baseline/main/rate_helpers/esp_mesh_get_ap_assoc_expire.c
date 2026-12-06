/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int map_assoc_expire;

int esp_mesh_get_ap_assoc_expire(void)
{
    return map_assoc_expire;
}
