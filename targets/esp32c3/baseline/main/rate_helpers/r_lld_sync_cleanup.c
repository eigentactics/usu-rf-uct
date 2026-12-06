/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *sync_env_entry_t __attribute__((__may_alias__));

typedef uint8_t *(*alloc_fn_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn_t)(void *);
typedef void (*release_fn_t)(void *);
typedef uint32_t (*finish_fn_t)(uint32_t, uint32_t);

uint32_t r_lld_sync_cleanup(void *arg, uint32_t status)
{
    uint32_t index = (uint32_t)(uintptr_t)arg;
    uint32_t offset = index << 2;
    volatile sync_env_entry_t *slot =
        (volatile sync_env_entry_t *)(uintptr_t)
        ((uintptr_t)lld_sync_env + offset);

    if (*slot == 0)
        return index;

    void **modules = *(void **volatile *)&r_modules_funcs_p;
    uint8_t *message = ((alloc_fn_t)modules[200 / 4])(517, 0, 255, 2);
    message[0] = (uint8_t)index;
    message[1] = (uint8_t)status;

    modules = *(void **volatile *)&r_modules_funcs_p;
    ((send_fn_t)modules[224 / 4])(message);

    modules = *(void **volatile *)&r_modules_funcs_p;
    ((release_fn_t)modules[272 / 4])(*slot);

    void **ip = *(void **volatile *)&r_ip_funcs_p;
    *slot = 0;
    finish_fn_t finish = (finish_fn_t)((void *volatile *)ip)[360 / 4];
    return finish(0, 1);
}
