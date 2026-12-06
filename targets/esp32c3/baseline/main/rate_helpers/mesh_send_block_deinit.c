/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t send_block_mbox[12];
extern void *send_block_task;
extern void **g_osi_funcs_p;

extern void esp_mesh_free_mbox(void *mbox);
extern void esp_mesh_free_context(void *context, const char *function,
                                  uint32_t line);

typedef uint32_t alias_word __attribute__((__may_alias__));
typedef uint32_t (*receive_fn)(void *queue, void *item, uint32_t ticks);
typedef uint32_t (*task_delete_fn)(void *task);

uint32_t mesh_send_block_deinit(void)
{
    volatile alias_word *const mbox =
        (volatile alias_word *)(void *)send_block_mbox;
    uint32_t item[6];

    for (;;) {
        uint32_t queue = mbox[0];
        if (queue == 0)
            break;

        receive_fn receive = (receive_fn)g_osi_funcs_p[29];
        if (receive((void *)(uintptr_t)queue, item, 0) != 1)
            break;

        if (item[3] == 0) {
            esp_mesh_free_context(0, __func__, 0xdf3);
            ((volatile uint32_t *)item)[3] = 0;
        }
    }

    esp_mesh_free_mbox(send_block_mbox);

    void *task = *(void *volatile *)&send_block_task;
    mbox[0] = 0;
    mbox[1] = 0;
    mbox[2] = 0;

    if (task == 0)
        return 0;

    task_delete_fn delete_task = (task_delete_fn)g_osi_funcs_p[38];
    uint32_t result = delete_task(task);
    send_block_task = 0;
    return result;
}
