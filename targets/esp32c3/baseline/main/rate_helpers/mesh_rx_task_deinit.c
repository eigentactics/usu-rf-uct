/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_rx_mbox[12];
extern void *mesh_rx_task;
extern void **g_osi_funcs_p;

extern void esp_mesh_free_mbox(void *mbox);
extern void esp_mesh_free_context(void *context, const char *function, int line);

typedef uint32_t mbox_word_t __attribute__((__may_alias__));
typedef uint32_t (*queue_receive_fn)(void *queue, void *item, uint32_t ticks);
typedef uint32_t (*task_delete_fn)(void *task);

uint32_t mesh_rx_task_deinit(void)
{
    static const char function_name[] = "mesh_rx_task_deinit";
    volatile mbox_word_t *const mbox = (volatile mbox_word_t *)mesh_rx_mbox;
    void *volatile *const task_slot = &mesh_rx_task;
    void *context = 0;

    for (;;) {
        void *queue = (void *)(uintptr_t)mbox[0];
        if (queue == 0)
            break;

        queue_receive_fn receive = (queue_receive_fn)g_osi_funcs_p[116 / 4];
        if (receive(queue, &context, 0) != 1)
            break;

        if (context != 0) {
            esp_mesh_free_context(context, function_name, 616);
            context = 0;
        }
    }

    esp_mesh_free_mbox(mesh_rx_mbox);
    void *task = *task_slot;
    mbox[0] = 0;
    mbox[1] = 0;
    mbox[2] = 0;

    if (task == 0)
        return 0;

    task_delete_fn delete_task = (task_delete_fn)g_osi_funcs_p[152 / 4];
    uint32_t result = delete_task(task);
    *task_slot = 0;
    return result;
}
