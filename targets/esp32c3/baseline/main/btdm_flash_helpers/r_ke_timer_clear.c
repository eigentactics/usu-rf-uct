/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct co_list;

struct ke_timer {
    struct ke_timer *next;
    uint16_t id;
    uint16_t task;
    uint32_t time;
};

_Static_assert(offsetof(struct ke_timer, id) == 4, "timer id offset");
_Static_assert(offsetof(struct ke_timer, task) == 6, "timer task offset");
_Static_assert(offsetof(struct ke_timer, time) == 8, "timer deadline offset");

typedef bool (*timer_compare_fn)(const void *, uint32_t);

/* ke_env + 16 is the timer queue (struct co_list, first word = head). */
extern unsigned char ke_env[];
extern void *r_co_list_pop_front(struct co_list *list);
extern void *r_ke_queue_extract(struct co_list *list,
                                timer_compare_fn compare, uint32_t key);
extern bool r_cmp_timer_id(const void *node, uint32_t key);
extern void r_rwip_timer_10ms_set(uint32_t deadline);
extern bool r_ke_time_past(uint32_t deadline);
extern void r_ke_event_set(uint32_t event);
extern void r_ble_log_internal_x1(uint32_t code, uint32_t arg);
extern void r_ke_free(void *ptr);

#define KE_TIMER_QUEUE ((struct co_list *)(ke_env + 16))
#define KE_TIMER_HEAD (*(struct ke_timer *volatile *)(ke_env + 16))

void r_ke_timer_clear(uint16_t id, uint16_t task)
{
    struct ke_timer *removed = KE_TIMER_HEAD;

    if (removed == NULL)
        return;

    if (removed->id == id && removed->task == task) {
        (void)r_co_list_pop_front(KE_TIMER_QUEUE);
        const struct ke_timer *next = KE_TIMER_HEAD;
        r_rwip_timer_10ms_set(next != NULL ? next->time : UINT32_MAX);
        if (next != NULL && r_ke_time_past(next->time))
            r_ke_event_set(4);
    } else {
        uint32_t key = ((uint32_t)id << 16) | (uint32_t)task;
        removed = r_ke_queue_extract(KE_TIMER_QUEUE, r_cmp_timer_id, key);
        if (removed == NULL)
            return;
    }

    r_ble_log_internal_x1(UINT32_C(0x208a023d),
                          ((uint32_t)task << 16) | (uint32_t)id);
    r_ke_free(removed);
}
