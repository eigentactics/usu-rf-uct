/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwble_intr_handle[];
extern uint8_t bt_bb_intr_handle[];
extern void **r_osi_funcs_p;

typedef uint32_t handle_word_t __attribute__((__may_alias__));
typedef uint32_t (*intr_disable_fn)(uint32_t);

uint32_t r_intc_disable(void)
{
    uint32_t handle = *(const handle_word_t *)rwble_intr_handle;

    if (handle != 0) {
        (void)((intr_disable_fn)r_osi_funcs_p[52])(handle);
    }

    handle = *(const handle_word_t *)bt_bb_intr_handle;
    if (handle != 0) {
        return ((intr_disable_fn)r_osi_funcs_p[52])(handle);
    }

    return 0;
}
