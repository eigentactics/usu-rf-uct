/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t is_nwk_running;
extern uint32_t g_mesh_stop_event_group;
extern void **g_osi_funcs_p;

extern void esp_mesh_remove_children(uint32_t reason, uint32_t arg);
extern int esp_wifi_disconnect(void);
extern void clear_parent(void)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");
extern void esp_mesh_push_to_nwk_queue(void *message, uint32_t arg);
extern uint32_t mesh_nwk_task_deinit(void);

/* Use an alias so the compiler retains the external call and its result. */
extern void *mesh_memset(void *dst, int value, size_t size)
    __asm__("memset");

typedef uint32_t (*event_wait_fn)(uint32_t group, uint32_t bits,
                                 uint32_t clear_on_exit, uint32_t wait_all,
                                 uint32_t ticks);
typedef uint32_t (*ms_to_ticks_fn)(uint32_t ms);
typedef void (*delay_fn)(uint32_t ticks);

uint32_t esp_mesh_nwk_task_deinit(void)
{
    _Alignas(8) uint32_t message[46];
    void *initial_result = mesh_memset(message, 0, sizeof message);

    if (is_nwk_running == 0)
        return (uint32_t)(uintptr_t)initial_result;

    esp_mesh_remove_children(105, 0);
    (void)esp_wifi_disconnect();
    clear_parent();

    void **osi = g_osi_funcs_p;
    uint32_t group = g_mesh_stop_event_group;
    event_wait_fn wait = (event_wait_fn)osi[35];
    ms_to_ticks_fn to_ticks = (ms_to_ticks_fn)osi[40];
    uint32_t ticks = to_ticks(1100);
    (void)wait(group, 384, 0, 1, ticks);

    osi = g_osi_funcs_p;
    delay_fn delay = (delay_fn)osi[39];
    to_ticks = (ms_to_ticks_fn)osi[40];
    ticks = to_ticks(1100);
    delay(ticks);

    message[0] = 45;
    esp_mesh_push_to_nwk_queue(message, 0);

    osi = g_osi_funcs_p;
    group = g_mesh_stop_event_group;
    wait = (event_wait_fn)osi[35];
    (void)wait(group, 1, 0, 1, UINT32_MAX);

    return mesh_nwk_task_deinit();
}
