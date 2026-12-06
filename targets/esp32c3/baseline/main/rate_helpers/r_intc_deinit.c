/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Alignas(4) extern uint8_t rwble_intr_handle[];
_Alignas(4) extern uint8_t bt_bb_intr_handle[];
extern void **r_osi_funcs_p;

typedef uint32_t (*intr_free_fn)(void *);

uint32_t r_intc_deinit(void)
{
    void *handle;
    const uint32_t zero = 0;

    memcpy(&handle, rwble_intr_handle, sizeof handle);
    if (handle != NULL) {
        (void)((intr_free_fn)r_osi_funcs_p[3])(handle);
        memcpy(rwble_intr_handle, &zero, sizeof zero);
    }

    memcpy(&handle, bt_bb_intr_handle, sizeof handle);
    if (handle == NULL)
        return 0;

    uint32_t result = ((intr_free_fn)r_osi_funcs_p[3])(handle);
    memcpy(bt_bb_intr_handle, &zero, sizeof zero);
    return result;
}
