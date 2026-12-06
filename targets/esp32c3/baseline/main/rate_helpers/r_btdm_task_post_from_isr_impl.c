/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t g_rw_schd_queue[];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct task_post_message {
    uint8_t event;
    uint8_t subevent;
    uint16_t reserved;
    uint32_t value;
};

_Static_assert(offsetof(struct task_post_message, value) == 4,
               "Unexpected task message layout");
_Static_assert(sizeof(struct task_post_message) == 8,
               "Unexpected task message size");

typedef uint32_t (*queue_send_isr_fn)(uint32_t, const void *, int32_t *);
typedef void (*post_failure_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef const void *(*get_context_fn)(void);
typedef void (*notify_isr_fn)(uint32_t, int32_t *);
typedef void (*yield_isr_fn)(void);

__attribute__((section(".iram1.3")))
uint32_t r_btdm_task_post_from_isr_impl(uint32_t event, uint32_t subevent,
                                       uint32_t value, uint32_t allow_yield)
{
    union {
        struct task_post_message message;
        int32_t higher_priority_task_woken;
    } local;

    if (((UINT32_C(0x2f84) >> (event & 31u)) & 1u) != 0u) {
        queue_send_isr_fn send = (queue_send_isr_fn)r_osi_funcs_p[88 / 4];

        local.message.event = (uint8_t)event;
        local.message.subevent = (uint8_t)subevent;
        local.message.reserved = 0;
        local.message.value = value;

        uint32_t queue = *(const alias_u32 *)(const void *)g_rw_schd_queue;
        if (send(queue, &local.message, NULL) != 1u) {
            post_failure_fn report = (post_failure_fn)r_plf_funcs_p[12 / 4];
            report(event, subevent, "task.c", 97u);
        }
    }

    local.higher_priority_task_woken = 0;
    notify_isr_fn notify = (notify_isr_fn)r_osi_funcs_p[48 / 4];
    get_context_fn get_context = (get_context_fn)r_plf_funcs_p[248 / 4];
    const uint8_t *context = get_context();
    uint32_t handle = *(const alias_u32 *)(const void *)(context + 8);
    notify(handle, &local.higher_priority_task_woken);

    if (allow_yield != 0u && local.higher_priority_task_woken != 0) {
        yield_isr_fn yield_from_isr = (yield_isr_fn)r_osi_funcs_p[32 / 4];
        yield_from_isr();
    }

    return 0;
}
