/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct co_list_hdr;

struct co_list {
    struct co_list_hdr *first;
    struct co_list_hdr *last;
};

struct sch_arb_env_layout {
    struct co_list pending;
    void *programmed;
    struct co_list secondary;
};

struct osi_funcs_layout {
    uint32_t reserved[5];
    void (*enter_critical)(void);
    void (*exit_critical)(void);
};

_Static_assert(offsetof(struct sch_arb_env_layout, programmed) == 8,
               "unexpected programmed-element offset");
_Static_assert(offsetof(struct sch_arb_env_layout, secondary) == 12,
               "unexpected secondary-list offset");
_Static_assert(offsetof(struct osi_funcs_layout, enter_critical) == 20,
               "unexpected critical-entry offset");
_Static_assert(offsetof(struct osi_funcs_layout, exit_critical) == 24,
               "unexpected critical-exit offset");

extern struct sch_arb_env_layout sch_arb_env;
extern const struct osi_funcs_layout *r_osi_funcs_p;

extern struct co_list_hdr *r_co_list_pop_front(struct co_list *);
extern uint32_t r_co_list_extract(struct co_list *, struct co_list_hdr *);
extern void r_sch_arb_prog_timer(void);
extern void r_ble_log_internal_x2(uint32_t, uintptr_t, uint32_t);

uint8_t r_sch_arb_remove(void *element, uint32_t flag)
{
    uint8_t result = 0;

    r_osi_funcs_p->enter_critical();

    if (element != NULL) {
        if (sch_arb_env.programmed == element) {
            sch_arb_env.programmed = NULL;
        } else if (flag == 0) {
            struct co_list_hdr *node = element;

            if (sch_arb_env.pending.first == node) {
                (void)r_co_list_pop_front(&sch_arb_env.pending);
                r_sch_arb_prog_timer();
            } else if (r_co_list_extract(&sch_arb_env.pending, node) == 0) {
                uint32_t extracted =
                    r_co_list_extract(&sch_arb_env.secondary, node);
                result = (uint8_t)((extracted ^ UINT32_C(1)) << 1);
            }
        }
    }

    r_osi_funcs_p->exit_critical();
    r_ble_log_internal_x2(UINT32_C(0x20090229), (uintptr_t)element, result);
    return result;
}
