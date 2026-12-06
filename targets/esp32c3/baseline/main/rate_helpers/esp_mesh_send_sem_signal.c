/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_xmit_sem;
extern void **g_osi_funcs_p;

uint32_t esp_mesh_send_sem_signal(void)
{
    void *sem = mesh_xmit_sem;

    if (sem == 0)
        return 0;

    /* Byte offset 64 is slot 16 on the pinned ILP32 target. */
    return ((uint32_t (*)(void *))g_osi_funcs_p[16])(sem);
}
