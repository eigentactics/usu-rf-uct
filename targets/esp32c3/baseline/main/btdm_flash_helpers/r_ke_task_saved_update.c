/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct co_list;
struct co_list_hdr;

typedef bool (*ke_queue_predicate)(const struct co_list_hdr *, uint32_t);
typedef void (*osi_hook)(void);

struct osi_function_table {
    uint32_t reserved[5];
    osi_hook enter;
    osi_hook leave;
};

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct osi_function_table, enter) == 20,
               "incorrect enter hook offset");
_Static_assert(offsetof(struct osi_function_table, leave) == 24,
               "incorrect leave hook offset");

extern unsigned char ke_env[];
extern const struct osi_function_table *volatile r_osi_funcs_p;

extern bool r_cmp_dest_id(const struct co_list_hdr *, uint32_t);
extern struct co_list_hdr *r_ke_queue_extract(struct co_list *,
                                              ke_queue_predicate, uint32_t);
extern void r_co_list_push_back(struct co_list *, struct co_list_hdr *);
extern void r_ble_log_internal_x1(const char *, uintptr_t);
extern void r_ke_event_set(uint32_t);

struct co_list_hdr *r_ke_task_saved_update(uint32_t task_id)
{
    struct co_list *const ready = (struct co_list *)(void *)ke_env;
    struct co_list *const saved = (struct co_list *)(void *)(ke_env + 8);

    for (;;) {
        struct co_list_hdr *item =
            r_ke_queue_extract(saved, r_cmp_dest_id, task_id);

        if (item == NULL)
            return item;

        r_osi_funcs_p->enter();
        r_co_list_push_back(ready, item);
        r_osi_funcs_p->leave();
        r_ble_log_internal_x1((const char *)(uintptr_t)0x404a023au,
                             (uintptr_t)item);
        r_ke_event_set(3u);
    }
}
