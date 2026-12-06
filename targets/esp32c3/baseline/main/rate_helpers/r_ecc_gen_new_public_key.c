/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t BasePoint_x_256[];
extern uint8_t BasePoint_y_256[];

uint32_t r_ecc_gen_new_public_key(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    typedef uint32_t (*ecc_callback_t)(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t, uint32_t);

    ecc_callback_t callback =
        (ecc_callback_t)r_modules_funcs_p[872u / sizeof(void *)];

    return callback(1u, arg0,
                    (uint32_t)(uintptr_t)BasePoint_x_256,
                    (uint32_t)(uintptr_t)BasePoint_y_256,
                    arg1, arg2);
}
