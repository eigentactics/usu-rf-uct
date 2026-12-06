/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) llc_word_t;
typedef uint32_t (*state_get_fn)(uint32_t);
typedef uint32_t (*state_set_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*timer_set_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*message_free_fn)(void *);

uint32_t r_llc_proc_unreg(uint32_t link_id, uint32_t proc_id)
{
    uint32_t task_id = (link_id << 8) | UINT32_C(1);
    uint32_t state = ((state_get_fn)r_modules_funcs_p[84])(task_id);
    uintptr_t env_addr =
        *(const llc_word_t *)((uintptr_t)llc_env + (link_id << 2));

    if (proc_id > 1)
        ((assert_fn)r_plf_funcs_p[3])(link_id, proc_id, "llc.c", 491);

    llc_word_t *slot = (llc_word_t *)(env_addr + (proc_id << 2));
    if (*slot == 0)
        ((assert_fn)r_plf_funcs_p[3])(link_id, proc_id, "llc.c", 492);

    ((timer_set_fn)r_ip_funcs_p[419])(link_id, proc_id, 0);

    uint32_t result = ((message_free_fn)r_modules_funcs_p[54])(
        (void *)(uintptr_t)(*slot - UINT32_C(12)));
    *slot = 0;

    if (state == UINT32_C(255))
        return result;

    uint32_t mask = UINT32_C(1) << (proc_id & UINT32_C(31));
    return ((state_set_fn)r_modules_funcs_p[85])(
        task_id, (state & ~mask) & UINT32_C(255));
}
