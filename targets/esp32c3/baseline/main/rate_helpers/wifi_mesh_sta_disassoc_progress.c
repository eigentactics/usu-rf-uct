/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_mesh_sta_disassoc(void *);

int wifi_mesh_sta_disassoc_progress(void *arg)
{
    return wifi_mesh_sta_disassoc(arg);
}
