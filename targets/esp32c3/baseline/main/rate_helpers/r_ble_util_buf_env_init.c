/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void *p_ble_util_buf_env;

uint32_t r_ble_util_buf_env_init(void)
{
    typedef void *(*alloc_fn)(size_t);
    alloc_fn allocate = (alloc_fn)r_osi_funcs_p[30];
    void *env = allocate(444);
    p_ble_util_buf_env = env;
    return env != NULL;
}
