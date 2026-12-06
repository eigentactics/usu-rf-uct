/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct co_list_hdr {
    struct co_list_hdr *next;
};

struct co_list {
    struct co_list_hdr *first;
    struct co_list_hdr *last;
};

struct ke_env_prefix {
    struct co_list first_queue;
    struct co_list second_queue;
};

struct ke_msg;

extern struct ke_env_prefix ke_env;
extern void r_co_list_extract(struct co_list *list, struct co_list_hdr *node);
extern void r_ke_msg_free(struct ke_msg *msg);

void r_ke_task_msg_flush(uint8_t task_type)
{
    struct co_list_hdr *node = ke_env.first_queue.first;

    if (node == 0)
        return;

    for (unsigned pass = 0; ; ++pass) {
        while (node != 0) {
            struct co_list_hdr *current = node;
            unsigned char type = ((const unsigned char *)current)[6];
            node = current->next;

            if (type == task_type) {
                /* Both passes pass the list at offset zero to extract. */
                r_co_list_extract(&ke_env.first_queue, current);
                r_ke_msg_free((struct ke_msg *)current);
            }
        }

        if (pass != 0)
            return;

        node = ke_env.second_queue.first;
    }
}
