/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;

typedef void (*opaque_callback_t)(void);
typedef void *(*queue_extract_t)(void *, opaque_callback_t, uint32_t);
typedef void (*queue_push_t)(void *, void *);
typedef void (*critical_section_t)(void);
typedef void (*event_set_t)(uint32_t);

uint32_t r_ke_task_saved_update(uint32_t task_id)
{
    for (;;) {
        void **modules = r_modules_funcs_p;
        queue_extract_t extract = (queue_extract_t)modules[86];
        opaque_callback_t match = (opaque_callback_t)modules[80];
        void *msg = extract(ke_env + 8, match, task_id);

        if (msg == 0)
            return 0;

        ((critical_section_t)r_osi_funcs_p[5])();
        ((queue_push_t)r_modules_funcs_p[17])(ke_env, msg);
        ((critical_section_t)r_osi_funcs_p[6])();
        ((event_set_t)r_modules_funcs_p[66])(3);
    }
}
