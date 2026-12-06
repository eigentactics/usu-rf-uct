/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_xmit_sem;
extern void **g_osi_funcs_p;

uint32_t esp_mesh_send_sem_wait(void)
{
    void *sem = mesh_xmit_sem;
    if (sem == 0)
        return 0;

    typedef uint32_t (*sem_wait_fn)(void *, uint32_t);
    sem_wait_fn wait = (sem_wait_fn)g_osi_funcs_p[15];
    return wait(sem, UINT32_MAX);
}
