/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_task_env[];
extern void **r_osi_funcs_p;

typedef void (*osi_hook_t)(uint32_t);
typedef uint32_t task_slot_t __attribute__((__may_alias__));

uint32_t r_ke_task_delete(uint32_t task)
{
    ((osi_hook_t)r_osi_funcs_p[5])(task);

    uint32_t status = 2;
    if (task <= 30u) {
        *(volatile task_slot_t *)(ke_task_env + 4u * task) = 0;
        status = 0;
    }

    ((osi_hook_t)r_osi_funcs_p[6])(status);
    return status;
}
