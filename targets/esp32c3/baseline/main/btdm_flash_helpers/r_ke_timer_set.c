/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct co_list;
struct co_list_hdr {
    struct co_list_hdr *next;
};

struct ke_timer {
    struct co_list_hdr hdr;
    uint16_t id;
    uint16_t task;
    uint32_t time;
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(struct ke_timer) == 12, "unexpected timer size");
_Static_assert(offsetof(struct ke_timer, id) == 4, "unexpected id offset");
_Static_assert(offsetof(struct ke_timer, task) == 6, "unexpected task offset");
_Static_assert(offsetof(struct ke_timer, time) == 8, "unexpected time offset");

typedef _Bool (*timer_id_cmp_t)(const struct co_list_hdr *, uint32_t);
typedef _Bool (*timer_time_cmp_t)(const struct co_list_hdr *,
                                 const struct co_list_hdr *);

extern unsigned char ke_env[];
extern _Bool r_cmp_timer_id(const struct co_list_hdr *, uint32_t);
extern _Bool r_cmp_abs_time(const struct co_list_hdr *,
                           const struct co_list_hdr *);
extern struct co_list_hdr *r_ke_queue_extract(struct co_list *,
                                              timer_id_cmp_t, uint32_t);
extern void r_ke_queue_insert(struct co_list *, struct co_list_hdr *,
                              timer_time_cmp_t);
extern void *r_ke_malloc(uint32_t, uint8_t);
extern void r_assert_err(const char *, const char *, int);
extern uint32_t r_ke_time(void);
extern _Bool r_ke_time_past(uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_rwip_timer_10ms_set(uint32_t);
extern void r_ke_event_set(uint32_t);

/*
 * The disassembly does not include the bytes of .LC0. If the allocation
 * failure diagnostic must match, define KE_TIMER_ASSERT_FILE to that literal.
 */
#ifndef KE_TIMER_ASSERT_FILE
#define KE_TIMER_ASSERT_FILE "ke_timer.c"
#endif

void r_ke_timer_set(uint16_t id, uint16_t task, uint32_t delay)
{
    unsigned char *const queue_addr = ke_env + 16;
    struct co_list *const queue = (struct co_list *)(void *)queue_addr;
    struct co_list_hdr **const head_slot =
        (struct co_list_hdr **)(void *)queue_addr;
    const struct ke_timer *const old_head =
        (const struct ke_timer *)*head_slot;

    if (delay == 0)
        delay = 1;
    else if (delay >= UINT32_C(0x400000))
        delay = UINT32_C(0x3fffff);

    const _Bool replaced_head =
        old_head != NULL && old_head->id == id && old_head->task == task;
    const uint32_t key = ((uint32_t)id << 16) | (uint32_t)task;
    struct ke_timer *timer =
        (struct ke_timer *)r_ke_queue_extract(queue, r_cmp_timer_id, key);

    if (timer == NULL) {
        timer = r_ke_malloc(12, 2);
        if (timer == NULL)
            r_assert_err(NULL, KE_TIMER_ASSERT_FILE, 250);
        timer->id = id;
        timer->task = task;
    }

    const uint32_t deadline = r_ke_time() + delay;
    timer->time = deadline & UINT32_C(0x007fffff);
    r_ke_queue_insert(queue, &timer->hdr, r_cmp_abs_time);

    r_ble_log_internal_x3(UINT32_C(0x208a023c), delay, timer->time,
                          ((uint32_t)task << 16) | (uint32_t)id);

    const struct ke_timer *const head =
        (const struct ke_timer *)*head_slot;
    if (replaced_head || timer == head)
        r_rwip_timer_10ms_set(head->time);

    if (r_ke_time_past(deadline))
        r_ke_event_set(4);
}
