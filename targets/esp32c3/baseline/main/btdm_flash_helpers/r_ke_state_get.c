/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct ke_msg_handler;

struct ke_task_desc {
    const struct ke_msg_handler *msg_handler_tab;
    uint8_t *state;
    uint16_t idx_max;
};

extern const struct ke_task_desc *ke_task_env[];
extern void r_assert_err(const char *condition, const char *file, int line);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ke_task.c", .LC0 of ke_task.o, exported by the archive rewrite. */
extern const char ke_task_file[] __asm__("w59_ke_task_LC0");

_Static_assert(sizeof(void *) == 4, "RV32 pointer size required");
_Static_assert(offsetof(struct ke_task_desc, state) == 4, "state offset");
_Static_assert(offsetof(struct ke_task_desc, idx_max) == 8, "idx_max offset");

#define TASK_TYPE_MAX 31u

uint8_t r_ke_state_get(uint16_t id)
{
    unsigned int type = id & 0xffu;
    unsigned int index = id >> 8;
    const struct ke_task_desc *desc;

    if (type >= TASK_TYPE_MAX) {
        r_assert_err(0, ke_task_file, 475);
        goto no_task;
    }

    desc = ke_task_env[type];
    if (desc == NULL) {
no_task:
        /* Retail asserts and then dereferences the NULL descriptor. */
        r_assert_param(type, index, ke_task_file, 482);
        (void)*(volatile const uint16_t *)offsetof(struct ke_task_desc, idx_max);
        __builtin_trap();
    }

    if (index >= desc->idx_max) {
        r_assert_param(index, desc->idx_max, ke_task_file, 483);
        if (index >= desc->idx_max)
            return UINT8_MAX;
    }

    return desc->state[index];
}
