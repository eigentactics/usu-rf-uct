/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_ke_msg_forward(void *param, uint32_t dest_id, uint32_t src_id)
{
    typedef uint32_t (*dispatch_fn)(void *, uint32_t, uint32_t);
    void **table = *(void **volatile *)&r_modules_funcs_p;
    uintptr_t addr = (uintptr_t)param;

    *(volatile uint16_t *)(addr - 6u) = (uint16_t)dest_id;
    *(volatile uint16_t *)(addr - 4u) = (uint16_t)src_id;

    dispatch_fn dispatch = (dispatch_fn)((void *volatile *)table)[56];
    return dispatch(param, dest_id, src_id);
}
