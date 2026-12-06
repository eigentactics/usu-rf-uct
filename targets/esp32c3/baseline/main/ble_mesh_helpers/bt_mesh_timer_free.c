/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);

int bt_mesh_timer_free(void *timer_slot)
{
    void *timer;
    memcpy(&timer, timer_slot, sizeof timer);
    if (timer == NULL)
        return 0;

    int result = bt_mesh_ext_timer_free(timer);

    memcpy(&timer, timer_slot, sizeof timer);
    bt_mesh_ext_free(timer);

    timer = NULL;
    memcpy(timer_slot, &timer, sizeof timer);
    return result;
}
