/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef struct {
    uint32_t low;
    uint32_t high;
} rwble_init_pair;

typedef rwble_init_pair (*rwble_pair_fn)(void);
typedef void (*rwble_init_step_fn)(uint32_t);
typedef uint32_t (*rwble_init_final_fn)(uint32_t);

uint32_t r_rwble_init(uint32_t init_type)
{
    if (init_type == 0) {
        rwble_init_pair pair =
            ((rwble_pair_fn)r_modules_funcs_p[708 / 4])();
        ((rwble_init_step_fn)r_osi_funcs_p[132 / 4])(pair.low + pair.high);
    }

    ((rwble_init_step_fn)r_ip_funcs_p[292 / 4])(init_type);
    ((rwble_init_step_fn)r_ip_funcs_p[1216 / 4])(init_type);
    ((rwble_init_step_fn)r_ip_funcs_p[572 / 4])(init_type);
    ((rwble_init_step_fn)r_ip_funcs_p[240 / 4])(init_type);

    if (init_type != 0) {
        ((rwble_init_step_fn)r_ip_funcs_p[596 / 4])(init_type);
    }

    ((rwble_init_step_fn)r_ip_funcs_p[1632 / 4])(init_type);
    return ((rwble_init_final_fn)r_ip_funcs_p[1236 / 4])(init_type);
}
