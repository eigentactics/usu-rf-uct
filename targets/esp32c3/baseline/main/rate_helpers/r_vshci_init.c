/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t TASK_DESC_VSHCI[];

uint32_t r_vshci_init(uint32_t arg)
{
    typedef uint32_t (*task_setup_fn)(uint32_t, uint8_t *);
    typedef uint32_t (*init_fn)(uint32_t);

    if (arg == 0) {
        task_setup_fn setup = (task_setup_fn)r_modules_funcs_p[89];
        arg = setup(3, TASK_DESC_VSHCI);
    }

    init_fn init = (init_fn)r_modules_funcs_p[156];
    return init(arg);
}
