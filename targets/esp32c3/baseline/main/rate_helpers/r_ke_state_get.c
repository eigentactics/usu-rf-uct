/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_task_env[];
extern void **r_plf_funcs_p;

typedef void (*assert_type_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);

static const char ke_task_file[] = "ke_task.c";

uint32_t r_ke_state_get(uint32_t task_id)
{
    uint32_t type = task_id & UINT32_C(0xff);
    uint32_t index = task_id >> 8;
    const uint8_t *desc;
    const uint8_t *states;
    uint16_t count;

    if (type > 30) {
        ((assert_type_fn)r_plf_funcs_p[2])(0, ke_task_file, 475);
        desc = 0;
    } else {
        __builtin_memcpy(&desc, ke_task_env + 4u * type, sizeof desc);
    }

    if (!desc) {
        ((assert_param_fn)r_plf_funcs_p[3])(type, index, ke_task_file, 482);
        __asm__ volatile ("lhu a5, 8(zero)\n\tebreak" ::: "a5", "memory");
        __builtin_unreachable();
    }

    __builtin_memcpy(&count, desc + 8, sizeof count);
    if (index >= count) {
        ((assert_param_fn)r_plf_funcs_p[3])(index, count, ke_task_file, 483);
        __builtin_memcpy(&count, desc + 8, sizeof count);
        if (index >= count)
            return UINT32_C(255);
    }

    __builtin_memcpy(&states, desc + 4, sizeof states);
    return states[index];
}
