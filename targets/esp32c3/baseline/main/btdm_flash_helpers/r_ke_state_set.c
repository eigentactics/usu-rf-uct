/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct ke_task_descriptor {
    uint32_t opaque_word_at_0;
    uint8_t *states;
    uint16_t instance_count;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct ke_task_descriptor, states) == 4,
               "unexpected state pointer offset");
_Static_assert(offsetof(struct ke_task_descriptor, instance_count) == 8,
               "unexpected instance count offset");

extern struct ke_task_descriptor *ke_task_env[];
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_assert_param(uint32_t value, uint32_t limit,
                           const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t argument);
extern void r_ke_task_saved_update(uint16_t task_id);

/* Override with the archive's .LC0 string if exact diagnostics are needed. */
#ifndef KE_TASK_ASSERT_FILE
#define KE_TASK_ASSERT_FILE "ke_task.c"
#endif

void r_ke_state_set(uint16_t task_id, uint8_t new_state)
{
    uint32_t type = task_id & UINT32_C(0xff);
    uint32_t instance = (uint32_t)task_id >> 8;
    struct ke_task_descriptor *desc = NULL;

    if (type > 30) {
        r_assert_err(0, KE_TASK_ASSERT_FILE, 437);
    } else {
        desc = ke_task_env[type];
    }

    if (desc == NULL) {
        r_assert_param(type, instance, KE_TASK_ASSERT_FILE, 444);
        __asm__ volatile ("lhu zero, 8(zero)\n\tebreak" ::: "memory");
        __builtin_unreachable();
    }

    uint32_t count = desc->instance_count;
    if (instance >= count)
        r_assert_param(instance, count, KE_TASK_ASSERT_FILE, 445);

    r_ble_log_internal_x1(UINT32_C(0x406a023b),
                         ((uint32_t)new_state << 16) | (uint32_t)task_id);

    if (instance >= desc->instance_count)
        return;

    uintptr_t address = (uintptr_t)desc->states + instance;
    if (address == 0)
        r_assert_err(0, KE_TASK_ASSERT_FILE, 454);

    uint8_t *state = (uint8_t *)address;
    if (*state != new_state) {
        *state = new_state;
        r_ke_task_saved_update(task_id);
    }
}
