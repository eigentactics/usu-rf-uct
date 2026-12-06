/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct sch_arb_elt_tag sch_arb_elt_t;

struct sch_arb_elt_tag {
    sch_arb_elt_t *next;
    volatile uint32_t clock;
    uint32_t phase;
    uint32_t deadline;
    uint32_t duration;
    uint16_t flags;
    uint8_t priority;
};

typedef struct {
    sch_arb_elt_t *head;
    sch_arb_elt_t *tail;
} arb_list_t;

struct arb_env {
    arb_list_t waiting;
    sch_arb_elt_t *active;
    arb_list_t canceled;
};

typedef void (*irq_hook_t)(void);

struct arb_osi_table {
    uint32_t unused[5];
    irq_hook_t enter;
    irq_hook_t leave;
};

/* Returned in a0 and a1 under the RV32 ILP32 ABI. */
typedef struct {
    uint32_t clock;
    uint32_t phase;
} arb_time_t;

_Static_assert(sizeof(void *) == 4 && sizeof(irq_hook_t) == 4,
               "RV32 ILP32 required");
_Static_assert(offsetof(sch_arb_elt_t, clock) == 4 &&
               offsetof(sch_arb_elt_t, phase) == 8 &&
               offsetof(sch_arb_elt_t, deadline) == 12 &&
               offsetof(sch_arb_elt_t, duration) == 16 &&
               offsetof(sch_arb_elt_t, flags) == 20 &&
               offsetof(sch_arb_elt_t, priority) == 22,
               "unexpected scheduler element layout");
_Static_assert(offsetof(struct arb_env, active) == 8 &&
               offsetof(struct arb_env, canceled) == 12,
               "unexpected scheduler environment layout");
_Static_assert(offsetof(struct arb_osi_table, enter) == 20 &&
               offsetof(struct arb_osi_table, leave) == 24,
               "unexpected OSI table layout");

extern struct arb_env sch_arb_env;
extern const struct arb_osi_table *r_osi_funcs_p;
extern uint8_t rwip_prog_delay;

extern arb_time_t r_rwip_time_get(void);
extern uint8_t r_sch_arb_conflict_check(sch_arb_elt_t *, sch_arb_elt_t *);
extern void r_co_list_extract_sublist(arb_list_t *, sch_arb_elt_t *,
                                     sch_arb_elt_t *);
extern void r_co_list_push_back_sublist(arb_list_t *, sch_arb_elt_t *,
                                       sch_arb_elt_t *);
extern void r_co_list_insert_after(arb_list_t *, sch_arb_elt_t *,
                                  sch_arb_elt_t *);
extern void r_co_list_push_front(arb_list_t *, sch_arb_elt_t *);
extern void r_sch_arb_prog_timer(void);
extern void r_sch_arb_elt_cancel(sch_arb_elt_t *);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_assert_err(const char *condition, const char *file, int line);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "sch_arb.c", .LC0 of sch_arb.o, exported by the archive rewrite. */
extern const char sch_arb_file[] __asm__("w59_sch_arb_LC0");

#define CLOCK_MASK UINT32_C(0x0fffffff)
#define CLOCK_HALF UINT32_C(0x08000000)
#define PHASES_PER_TICK UINT32_C(625)
/* Valid durations: one tick (625 us) up to 400 ms. */
#define ARB_DURATION_MIN PHASES_PER_TICK
#define ARB_DURATION_MAX UINT32_C(400000)

static int deadline_exceeded(const sch_arb_elt_t *elt)
{
    uint32_t deadline = elt->deadline;
    uint32_t start = elt->clock;
    uint32_t forward = (deadline - start) & CLOCK_MASK;
    int32_t remaining;

    if (forward <= CLOCK_HALF)
        remaining = (int32_t)forward;
    else
        remaining = -(int32_t)((start - deadline) & CLOCK_MASK);

    return remaining < (int32_t)(elt->duration / PHASES_PER_TICK);
}

uint8_t r_sch_arb_insert(sch_arb_elt_t *elt)
{
    uint8_t status = 1;
    uint8_t displaced = 0;
    sch_arb_elt_t *prev = NULL;
    sch_arb_elt_t *first = NULL;
    sch_arb_elt_t *last = NULL;
    sch_arb_elt_t *cur;
    arb_time_t now;
    uint32_t start;
    uint32_t mode;

    if (elt->duration - ARB_DURATION_MIN > ARB_DURATION_MAX - ARB_DURATION_MIN)
        r_assert_param(elt->duration, 0, sch_arb_file, 662);
    if (elt->phase >= PHASES_PER_TICK)
        r_assert_err(0, sch_arb_file, 663);

    r_osi_funcs_p->enter();
    now = r_rwip_time_get();
    now.clock = (now.clock + rwip_prog_delay) & CLOCK_MASK;
    now.phase += UINT32_C(1000);

    while (now.phase >= PHASES_PER_TICK) {
        now.clock = (now.clock + 1u) & CLOCK_MASK;
        now.phase -= PHASES_PER_TICK;
    }

    start = elt->clock;
    mode = elt->flags >> 14;
    if (((start - now.clock) & CLOCK_MASK) > UINT32_C(0x07fffffe) ||
        (start == now.clock && elt->phase < now.phase)) {
        uint32_t phase;

        if (mode == 0)
            goto finish;

        phase = elt->phase;
        elt->clock = now.clock;
        if (phase < now.phase)
            elt->clock = (now.clock + 1u) & CLOCK_MASK;
    }

    if (mode > 1 && deadline_exceeded(elt))
        goto finish;

    cur = sch_arb_env.active;
    if (cur == NULL)
        cur = sch_arb_env.waiting.head;

    while (cur != NULL) {
        if (cur == elt)
            r_assert_err(0, sch_arb_file, 750);
        uint32_t conflict = r_sch_arb_conflict_check(elt, cur);

        if (conflict == 0)
            break;

        if (conflict != 5) {
            uint32_t incoming_priority = elt->priority;
            uint32_t current_priority = cur->priority;

            if (current_priority < incoming_priority &&
                cur != sch_arb_env.active) {
                if (first == NULL)
                    first = cur;
                displaced = (uint8_t)(displaced + 1u);
                last = cur;

                if ((conflict & UINT32_C(253)) == 1)
                    break;
            } else if ((elt->flags >> 14) != 0) {
                uint32_t end_phase = cur->phase + cur->duration;
                uint32_t next_clock = cur->clock +
                                      end_phase / PHASES_PER_TICK;

                if (elt->phase < end_phase % PHASES_PER_TICK)
                    ++next_clock;
                elt->clock = next_clock & CLOCK_MASK;

                displaced = 0;
                first = NULL;
                last = NULL;
            } else {
                if (current_priority >= incoming_priority ||
                    cur != sch_arb_env.active ||
                    (uint8_t)(conflict - 3u) > 1u)
                    goto finish;
                if (conflict == 3)
                    break;
            }
        }

        if ((elt->flags >> 14) > 1 && deadline_exceeded(elt))
            goto finish;

        if (cur == sch_arb_env.active) {
            cur = sch_arb_env.waiting.head;
        } else {
            if (displaced == 0)
                prev = cur;
            cur = cur->next;
        }
    }

    if (first != NULL) {
        r_co_list_extract_sublist(&sch_arb_env.waiting, prev, last);
        r_co_list_push_back_sublist(&sch_arb_env.canceled, first, last);
    }

    if (prev != NULL) {
        r_co_list_insert_after(&sch_arb_env.waiting, prev, elt);
    } else {
        r_co_list_push_front(&sch_arb_env.waiting, elt);
        r_sch_arb_prog_timer();
    }

    status = 0;
    if (first != NULL)
        r_sch_arb_elt_cancel(elt);

finish:
    r_osi_funcs_p->leave();
    {
        uint32_t log_status = ((uint32_t)elt->priority << 8) | status;
        uint32_t duration = elt->duration;
        uint32_t clock = elt->clock;

        r_ble_log_internal_x3(UINT32_C(0x20090228), clock, duration,
                              log_status);
    }
    return status;
}
