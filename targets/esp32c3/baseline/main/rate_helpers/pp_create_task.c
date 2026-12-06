/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

extern void **g_osi_funcs_p;
extern void *pp_task_hdl;
extern void *s_wifi_queue;
extern void *xphyQueue;
extern void *s_pp_task_create_sem;

extern void ppTask(void *);
extern uint32_t config_get_wifi_task_stack_size(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t (*get_priority_fn)(void);
typedef void (*delete_fn)(void *);
typedef void *(*create_object_fn)(uint32_t, uint32_t);
typedef int32_t (*create_task_fn)(void (*)(void *), const char *, uint32_t,
                                  void *, uint32_t, void **, uint32_t);
typedef int32_t (*take_semaphore_fn)(void *, uint32_t);
typedef void (*delay_fn)(uint32_t);

#define OSI_FN(type, offset) ((type)g_osi_funcs_p[(offset) / 4u])

static uint32_t read_le32(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t pp_create_task(uint32_t unused)
{
    uint32_t core_id = read_le32(&g_wifi_menuconfig.wifi_task_core_id);
    uint32_t initial_priority = OSI_FN(get_priority_fn, 168)();
    void *handle;
    const char *failure; /* retail shares one wifi_log call between the failures */

    (void)unused;

    if (pp_task_hdl != 0) {
        wifi_log(6, 1, 2, "create wifi task: task not null");
        OSI_FN(delete_fn, 152)(pp_task_hdl);
    }

    if (s_wifi_queue != 0) {
        wifi_log(6, 1, 2, "create wifi task: queue not null");
        OSI_FN(delete_fn, 380)(s_wifi_queue);
    }

    handle = OSI_FN(create_object_fn, 376)(200, 8);
    s_wifi_queue = handle;
    if (handle == 0) {
        wifi_log(6, 1, 1, "create wifi task: failed to create queue");
        return 257;
    }

    handle = (void *)(uintptr_t)read_le32(handle);
    xphyQueue = handle;
    failure = "create wifi task: failed to create queue";
    if (handle == 0)
        goto fail;

    handle = OSI_FN(create_object_fn, 52)(1, 0);
    s_pp_task_create_sem = handle;
    failure = "create wifi task: failed to create sem";
    if (handle == 0)
        goto fail;

    {
        create_task_fn create_task = OSI_FN(create_task_fn, 144);
        uint32_t stack_size = config_get_wifi_task_stack_size();
        uint32_t priority = OSI_FN(get_priority_fn, 168)() - 2u;

        failure = "create wifi task: failed to create task";
        if (create_task(ppTask, "wifi", stack_size, 0, priority,
                        &pp_task_hdl, core_id) != 1)
            goto fail;
    }

    OSI_FN(take_semaphore_fn, 60)(s_pp_task_create_sem, UINT32_MAX);
    OSI_FN(delay_fn, 156)(1);
    OSI_FN(delete_fn, 56)(s_pp_task_create_sem);

    handle = pp_task_hdl;
    s_pp_task_create_sem = 0;

    {
        uint32_t stack_size = config_get_wifi_task_stack_size();
        wifi_log(6, 1, 3, "wifi driver task: %x, prio:%d, stack:%d, core=%d", handle, (uint8_t)(initial_priority - 2u),
                 stack_size, core_id);
    }
    return 0;

fail:
    wifi_log(6, 2048, 1, failure);

    handle = s_wifi_queue;
    if (handle != 0) {
        OSI_FN(delete_fn, 380)(handle);
        s_wifi_queue = 0;
    }

    handle = s_pp_task_create_sem;
    if (handle != 0)
        OSI_FN(delete_fn, 56)(handle);

    pp_task_hdl = 0;
    return 257;
}
