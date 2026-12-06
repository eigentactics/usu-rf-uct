/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_ioctl_sem;
extern void **g_osi_funcs_p;

uint32_t esp_mesh_io_sem_wait(void)
{
    void *sem = mesh_ioctl_sem;
    if (sem == 0)
        return 0;

    typedef uint32_t (*sem_take_fn)(void *, uint32_t);
    sem_take_fn sem_take = (sem_take_fn)g_osi_funcs_p[15];
    return sem_take(sem, UINT32_MAX);
}
