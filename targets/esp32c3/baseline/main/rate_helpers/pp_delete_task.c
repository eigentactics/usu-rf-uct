/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *pp_task_hdl;
extern void *s_wifi_queue;
extern void *s_pp_task_del_sem;

extern uint32_t pp_delete_task_manually(void);
extern int32_t pp_post(uint32_t signal, void *parameter);

typedef void *(*sem_create_fn)(uint32_t, uint32_t);
typedef void (*sem_delete_fn)(void *);
typedef int32_t (*sem_take_fn)(void *, uint32_t);
typedef void (*task_delay_fn)(uint32_t);

uint32_t pp_delete_task(void)
{
    if (pp_task_hdl == 0 || s_wifi_queue == 0)
        return pp_delete_task_manually();

    void *sem = ((sem_create_fn)g_osi_funcs_p[52 / 4])(1, 0);
    s_pp_task_del_sem = sem;
    if (sem == 0)
        return pp_delete_task_manually();

    if (pp_post(15, 0) == 0)
        (void)((sem_take_fn)g_osi_funcs_p[60 / 4])(s_pp_task_del_sem, UINT32_MAX);
    else
        (void)pp_delete_task_manually();

    ((task_delay_fn)g_osi_funcs_p[156 / 4])(1);
    ((sem_delete_fn)g_osi_funcs_p[56 / 4])(s_pp_task_del_sem);
    s_pp_task_del_sem = 0;
    return 0;
}
