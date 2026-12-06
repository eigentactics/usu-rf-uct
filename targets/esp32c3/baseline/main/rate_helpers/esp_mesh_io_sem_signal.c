/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_ioctl_sem;
extern void **g_osi_funcs_p;

uint32_t esp_mesh_io_sem_signal(void)
{
    void *sem = mesh_ioctl_sem;

    if (sem == 0)
        return 0;

    return ((uint32_t (*)(void *))g_osi_funcs_p[16])(sem);
}
