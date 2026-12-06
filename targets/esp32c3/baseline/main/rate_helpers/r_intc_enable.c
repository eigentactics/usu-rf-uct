/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwble_intr_handle[];
extern uint8_t bt_bb_intr_handle[];
extern void **r_osi_funcs_p;

typedef int32_t (*intr_enable_fn)(void *);

static inline uint32_t load_intr_handle(const uint8_t *storage)
{
    uint32_t handle;
    __builtin_memcpy(&handle, __builtin_assume_aligned(storage, 4),
                     sizeof handle);
    return handle;
}

uint32_t r_intc_enable(void)
{
    uint32_t handle = load_intr_handle(rwble_intr_handle);
    if (handle != 0) {
        intr_enable_fn enable = (intr_enable_fn)r_osi_funcs_p[51];
        (void)enable((void *)(uintptr_t)handle);
    }

    handle = load_intr_handle(bt_bb_intr_handle);
    if (handle == 0)
        return 0;

    intr_enable_fn enable = (intr_enable_fn)r_osi_funcs_p[51];
    return (uint32_t)enable((void *)(uintptr_t)handle);
}
