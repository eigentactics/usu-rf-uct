/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t is_mesh_tx_started;
extern uint32_t g_mesh_stop_event_group;
extern uint8_t mesh_tx_task[48] __attribute__((aligned(4)));
extern void **g_osi_funcs_p;

extern void esp_mesh_push_to_ps_tx_queue(uint32_t);
extern uint32_t mesh_tx_task_deinit(void);

typedef uint32_t queue_word_t __attribute__((__may_alias__));
typedef int32_t (*queue_io_fn)(void *, void *, uint32_t);
typedef uint32_t (*queue_count_fn)(void *);
typedef uint32_t (*event_wait_fn)(uint32_t, uint32_t, int32_t, int32_t,
                                  uint32_t);

static uint32_t tx_task_deinit_impl(uint32_t incoming_a0)
    __asm__("esp_mesh_tx_task_deinit_impl") __attribute__((used, noinline));

static uint32_t tx_task_deinit_impl(uint32_t incoming_a0)
{
    uint32_t item = 15;
    void **volatile *const osi = &g_osi_funcs_p;
    volatile uint32_t *const stop_group = &g_mesh_stop_event_group;

    if (*(volatile uint8_t *)&is_mesh_tx_started == 0 || *stop_group == 0)
        return incoming_a0;

    esp_mesh_push_to_ps_tx_queue(15);

    for (unsigned offset = 0; offset < sizeof mesh_tx_task; offset += 24) {
        uint8_t *const task = mesh_tx_task + offset;
        volatile queue_word_t *const queue_word = (volatile queue_word_t *)task;

        for (;;) {
            void *queue = (void *)(uintptr_t)*queue_word;
            void **table = *osi;

            if (queue == 0 ||
                ((queue_io_fn)table[112 / 4])(queue, &item, 0) == 1) {
                *(volatile uint8_t *)(task + 12) = 0;
                break;
            }

            table = *osi;
            queue = (void *)(uintptr_t)*queue_word;
            int32_t count = (int32_t)((queue_count_fn)table[120 / 4])(queue);

            for (int32_t i = 0;; ++i) {
                table = *osi;
                queue = (void *)(uintptr_t)*queue_word;
                if (i >= count)
                    break;
                ((queue_io_fn)table[116 / 4])(queue, &item, 0);
            }

            item = 15;
        }
    }

    void **table = *osi;
    uint32_t group = *stop_group;
    ((event_wait_fn)table[140 / 4])(group, 6, 0, 1, UINT32_MAX);
    return mesh_tx_task_deinit();
}

/* The assembly's early exits return the incoming a0 unchanged. */
__attribute__((naked))
uint32_t esp_mesh_tx_task_deinit(void)
{
    __asm__("tail esp_mesh_tx_task_deinit_impl");
}
