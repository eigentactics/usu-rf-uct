/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_task_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);

static const char source_file[] = "ke_task.c";

static uint32_t __attribute__((__naked__, __noinline__))
ke_state_set_notify(uint32_t task_id, uint32_t count)
{
    __asm__(
        "la a5, r_modules_funcs_p\n\t"
        "lw a5, 0(a5)\n\t"
        "lw a5, 376(a5)\n\t"
        "jr a5"
    );
}

static uint32_t ke_state_set_impl(uint32_t task_id, uint32_t state)
    __asm__("ke_state_set_impl")
    __attribute__((__used__, __noinline__));

static uint32_t ke_state_set_impl(uint32_t task_id, uint32_t state)
{
    uint32_t type = task_id & 0xffu;
    uint32_t index = task_id >> 8;
    uintptr_t desc = 0;
    uint32_t result = task_id;

    if (type <= 30u) {
        desc = *(const alias_u32 *)(ke_task_env + 4u * type);
    } else {
        ((assert_fn)r_plf_funcs_p[2])(0, source_file, 437);
    }

    if (desc == 0) {
        ((assert_param_fn)r_plf_funcs_p[3])(type, index, source_file, 444);
        __asm__ volatile("lhu a5, 8(zero)\n\tebreak" ::: "a5", "memory");
        __builtin_unreachable();
    }

    uint32_t count = *(const volatile alias_u16 *)(desc + 8u);
    if (index >= count) {
        result = ((assert_param_fn)r_plf_funcs_p[3])(
            index, count, source_file, 445);
        count = *(const volatile alias_u16 *)(desc + 8u);
        if (index >= count)
            return result;
    }

    uintptr_t addr = *(const alias_u32 *)(desc + 4u) + index;
    if (addr == 0)
        result = ((assert_fn)r_plf_funcs_p[2])(0, source_file, 454);

    uint32_t old_state;
    __asm__ volatile("lbu %0, 0(%1)"
                     : "=r"(old_state) : "r"(addr) : "memory");
    if (old_state == state)
        return result;

    __asm__ volatile("sb %0, 0(%1)"
                     :: "r"(state), "r"(addr) : "memory");
    return ke_state_set_notify(task_id, count);
}

/* The ROM entry also consumes the incoming a1 as the new state. */
uint32_t __attribute__((__naked__)) r_ke_state_set(uint32_t task_id)
{
    __asm__("tail ke_state_set_impl");
}
