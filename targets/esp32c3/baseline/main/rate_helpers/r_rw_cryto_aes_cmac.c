/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*start_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t r_rw_cryto_aes_cmac(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                            uint32_t arg3, uint32_t arg4)
{
    void **table = r_modules_funcs_p;
    alloc_fn alloc = (alloc_fn)table[796 / 4];
    void *descriptor = table[832 / 4];
    uint32_t context = alloc(52, descriptor, arg3, arg4);

    table = r_modules_funcs_p;
    start_fn start = (start_fn)table[836 / 4];
    return start(context, arg0, arg1, arg2);
}
