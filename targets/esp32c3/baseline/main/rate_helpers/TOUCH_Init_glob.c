/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pTouchGlob;
extern void **g_osi_funcs_p;
extern uint32_t sc_smartconfig_restart(void *);

typedef void *(*touch_alloc_fn)(size_t, size_t);

__attribute__((used, noinline))
static uint32_t touch_init_glob_impl(uint32_t incoming_a0)
{
    if (pTouchGlob != NULL)
        return incoming_a0;

    touch_alloc_fn alloc = (touch_alloc_fn)g_osi_funcs_p[368 / sizeof(void *)];
    void *glob = alloc(420, 1);
    pTouchGlob = glob;

    if (glob == NULL)
        return sc_smartconfig_restart(NULL);

    ((unsigned char *)glob)[118] = 0xff;
    return (uint32_t)(uintptr_t)glob;
}

__attribute__((naked))
uint32_t TOUCH_Init_glob(void)
{
    /* The already-initialized path returns a0 unchanged from entry. */
    __asm__("tail touch_init_glob_impl");
}
