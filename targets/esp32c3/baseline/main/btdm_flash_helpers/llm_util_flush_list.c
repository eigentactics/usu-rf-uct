/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

struct co_list;
struct co_list_hdr;

extern struct co_list_hdr *r_co_list_pop_front(struct co_list *list);
extern void r_ke_free(void *ptr);

void *llm_util_flush_list(struct co_list *list)
{
    if (list != NULL) {
        struct co_list_hdr *entry;

        while ((entry = r_co_list_pop_front(list)) != NULL)
            r_ke_free(entry);
    }

    /* Both original exit paths leave a0 zero. */
    return NULL;
}
