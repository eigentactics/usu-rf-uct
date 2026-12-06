/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct co_list_hdr;

struct co_list {
    struct co_list_hdr *first;
    struct co_list_hdr *last;
};

struct osi_funcs {
    uint32_t reserved[5];
    void (*enter_critical)(void);
    void (*exit_critical)(void);
};

extern const struct osi_funcs *r_osi_funcs_p;
extern struct co_list sch_alarm_env;

extern struct co_list_hdr *r_co_list_pop_front(struct co_list *list);
extern uint8_t r_co_list_extract(struct co_list *list,
                                 struct co_list_hdr *node);
extern void r_sch_alarm_prog(void);
extern void r_ble_log_internal_x2(uint32_t code, uint32_t arg1, uint32_t arg2);

uint8_t r_sch_alarm_clear(struct co_list_hdr *alarm)
{
    uint8_t status;

    r_osi_funcs_p->enter_critical();

    if (alarm == sch_alarm_env.first) {
        (void)r_co_list_pop_front(&sch_alarm_env);
        status = 0;
        if (sch_alarm_env.first)
            r_sch_alarm_prog();
    } else {
        uint32_t extracted = r_co_list_extract(&sch_alarm_env, alarm);
        status = (uint8_t)((extracted ^ 1u) << 1);
    }

    r_ble_log_internal_x2(UINT32_C(0x40290225), (uint32_t)(uintptr_t)alarm,
                          status);
    r_osi_funcs_p->exit_critical();

    return status;
}
