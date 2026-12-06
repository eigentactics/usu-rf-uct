/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_task_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t task_word_t __attribute__((__may_alias__));

uint32_t r_ke_task_create(uint32_t task_type, uint32_t task_desc)
{
    uint32_t status;

    ((void (*)(uint32_t, uint32_t))r_osi_funcs_p[5])(task_type, task_desc);

    if (task_type > 30u) {
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
             r_plf_funcs_p[3])(task_type, 31u, "ke_task.c", 383u);
        status = 3u;
    } else {
        volatile task_word_t *slot =
            (volatile task_word_t *)(ke_task_env + 4u * task_type);

        if (*slot != 0u) {
            status = 4u;
        } else {
            *slot = task_desc;
            status = 0u;
        }
    }

    ((void (*)(uint32_t))r_osi_funcs_p[6])(status);
    return status;
}
