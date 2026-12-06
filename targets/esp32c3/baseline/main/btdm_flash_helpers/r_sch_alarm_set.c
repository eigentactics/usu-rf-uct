/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct alarm_node alarm_node;
struct alarm_node {
    alarm_node *next;
    uint32_t deadline;
};

typedef struct {
    alarm_node *head;
    alarm_node *tail;
} alarm_list;

typedef struct {
    uint32_t reserved[5];
    void (*enter)(void);
    uintptr_t (*leave)(void);
} alarm_osi_table;

extern const alarm_osi_table *r_osi_funcs_p;
extern alarm_list sch_alarm_env;

/* On RV32, the low and high words arrive in a0 and a1, respectively. */
extern uint64_t r_rwip_time_get(void);
extern void r_co_list_insert_after(alarm_list *, alarm_node *, alarm_node *);
extern void r_co_list_push_front(alarm_list *, alarm_node *);
extern void r_sch_alarm_prog(void);
extern void r_ble_log_internal_x2(uint32_t, alarm_node *, uint32_t);

_Static_assert(offsetof(alarm_node, deadline) == 4, "alarm layout");
_Static_assert(offsetof(alarm_osi_table, enter) == 20, "OSI enter slot");
_Static_assert(offsetof(alarm_osi_table, leave) == 24, "OSI leave slot");

uintptr_t r_sch_alarm_set(alarm_node *alarm)
{
    const uint32_t mask = UINT32_C(0x0fffffff);
    const uint32_t limit = UINT32_C(0x07fffffe);

    r_osi_funcs_p->enter();

    uint64_t now = r_rwip_time_get();
    uint32_t fraction = (uint32_t)(now >> 32);
    uint32_t advance = UINT32_C(624) - fraction > UINT32_C(500) ? 1u : 2u;
    uint32_t earliest = ((uint32_t)now + advance) & mask;

    if (((alarm->deadline - earliest) & mask) > limit)
        alarm->deadline = earliest;

    alarm_node *previous = NULL;
    for (alarm_node *node = sch_alarm_env.head; node != NULL; node = node->next) {
        if (((node->deadline - alarm->deadline) & mask) <= limit)
            break;
        previous = node;
    }

    if (previous != NULL) {
        r_co_list_insert_after(&sch_alarm_env, previous, alarm);
    } else {
        r_co_list_push_front(&sch_alarm_env, alarm);
        r_sch_alarm_prog();
    }

    r_ble_log_internal_x2(UINT32_C(0x40290224), alarm, alarm->deadline);

    /* The original tail-jumps through this slot, forwarding its a0 result. */
    return r_osi_funcs_p->leave();
}
