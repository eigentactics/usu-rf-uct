/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*module_call_t)(uint32_t, uint32_t, uint32_t);

uint32_t r_GF_Point_Jacobian_To_Affine256(uint32_t point,
                                        uint32_t x_out,
                                        uint32_t y_out)
{
    uint32_t scratch[14];
    const uint32_t tmp = (uint32_t)(uintptr_t)scratch;

    /* The original first call leaves the incoming a2 (y_out) in place. */
    ((module_call_t)r_modules_funcs_p[864u / 4u])(point + 88u, tmp, y_out);
    ((module_call_t)r_modules_funcs_p[924u / 4u])(point, tmp, x_out);
    return ((module_call_t)r_modules_funcs_p[924u / 4u])(point + 44u, tmp,
                                                         y_out);
}
