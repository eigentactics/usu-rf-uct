/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_arb_env[];
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) arb_word_t;
typedef void (*void_hook_t)(void);
typedef void *(*pop_front_hook_t)(void *);
typedef uint32_t (*extract_hook_t)(void *, void *);

uint32_t r_sch_arb_remove(uint32_t element, void *flag)
{
    uint32_t result = 0;

    ((void_hook_t)r_osi_funcs_p[5])();

    if (element != 0) {
        volatile arb_word_t *current =
            (volatile arb_word_t *)(sch_arb_env + 8);

        if (*current == element) {
            *current = 0;
        } else if (flag == 0) {
            uint32_t head = *(const volatile arb_word_t *)sch_arb_env;
            void **modules = r_modules_funcs_p;

            if (head == element) {
                ((pop_front_hook_t)modules[16])(sch_arb_env);
                ((void_hook_t)r_ip_funcs_p[429])();
            } else {
                void *entry = (void *)(uintptr_t)element;

                if (((extract_hook_t)modules[7])(sch_arb_env, entry) == 0) {
                    uint32_t removed = ((extract_hook_t)r_modules_funcs_p[7])(
                        sch_arb_env + 12, entry);
                    result = (uint8_t)((removed ^ 1u) << 1);
                }
            }
        }
    }

    ((void_hook_t)r_osi_funcs_p[6])();
    return result;
}
