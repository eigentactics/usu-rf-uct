/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

struct ke_timer_node {
    struct ke_timer_node *next;
    uint16_t id;
    uint16_t task;
    uint32_t deadline;
};

typedef struct ke_timer_node *timer_head_t __attribute__((__may_alias__));

typedef struct ke_timer_node *(*extract_fn)(void *, void *, uint32_t);
typedef struct ke_timer_node *(*alloc_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*time_fn)(void);
typedef void (*insert_fn)(void *, struct ke_timer_node *, void *);
typedef void (*schedule_fn)(uint32_t);
typedef uint32_t (*time_past_fn)(uint32_t);
typedef uint32_t (*event_set_fn)(uint32_t);

uint32_t r_ke_timer_set(uint32_t id, uint32_t task, uint32_t delay)
{
    void *queue = ke_env + 16;
    timer_head_t volatile *head_slot = queue;
    struct ke_timer_node *head = *head_slot;

    if (delay == 0)
        delay = 1;
    if (delay > UINT32_C(0x3fffff))
        delay = UINT32_C(0x3fffff);

    int was_head = head != 0 && head->id == id && head->task == task;

    void **modules = r_modules_funcs_p;
    struct ke_timer_node *timer =
        ((extract_fn)modules[344 / 4])(queue, modules[160 / 4],
                                       (id << 16) | task);

    if (timer == 0) {
        timer = ((alloc_fn)r_modules_funcs_p[288 / 4])(12, 2);
        if (timer == 0)
            ((assert_fn)r_plf_funcs_p[8 / 4])(0, "ke_timer.c", 250);

        ((volatile struct ke_timer_node *)timer)->id = (uint16_t)id;
        ((volatile struct ke_timer_node *)timer)->task = (uint16_t)task;
    }

    uint32_t absolute = delay + ((time_fn)r_modules_funcs_p[164 / 4])();
    timer->deadline = absolute & UINT32_C(0x007fffff);

    modules = r_modules_funcs_p;
    ((insert_fn)modules[348 / 4])(queue, timer, modules[156 / 4]);

    head = *head_slot;
    if (was_head || timer == head)
        ((schedule_fn)r_modules_funcs_p[716 / 4])(head->deadline);

    if (((time_past_fn)r_modules_funcs_p[172 / 4])(absolute) != 0)
        return ((event_set_fn)r_modules_funcs_p[264 / 4])(4);

    return 0;
}
