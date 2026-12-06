/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void mesh_send_stop_vote(int);

uint32_t esp_mesh_send_stop_vote(void)
{
    mesh_send_stop_vote(0);
    mesh_send_stop_vote(1);
    return 0;
}
