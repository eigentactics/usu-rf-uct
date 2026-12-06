/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t __attribute__((__may_alias__)) u16_alias;
typedef uint32_t __attribute__((__may_alias__)) u32_alias;

typedef void (*void_fn)(void);
typedef uint32_t (*return_fn)(void);
typedef void *(*pop_fn)(void *);
typedef uint32_t (*message_test_fn)(void *);
typedef void (*message_fn)(void *);
typedef void (*push_fn)(void *, void *);
typedef void (*event_fn)(uint32_t);
typedef uint32_t (*handler_fn)(uint16_t, void *, uint16_t, uint16_t);
typedef handler_fn (*handler_lookup_fn)(void *);
typedef void (*post_handler_fn)(uint32_t *, void *);
typedef void (*message_diag_fn)(uint16_t, uint16_t, const char *, uint32_t);
typedef void (*status_diag_fn)(uint32_t, const char *, uint32_t);

static const char source_file[] = "ke_task.c";

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static uint16_t load_u16(const uint8_t *p)
{
    return *(const u16_alias *)p;
}

uint32_t r_ke_task_schedule_hack(void)
{
    SLOT(r_osi_funcs_p, 20, void_fn)();
    uint8_t *msg = SLOT(r_modules_funcs_p, 64, pop_fn)(ke_env);
    SLOT(r_osi_funcs_p, 24, void_fn)();

    if (msg != 0) {
        *(u32_alias *)msg = UINT32_MAX;

        if (SLOT(r_modules_funcs_p, 284, message_test_fn)(msg) != 0) {
            SLOT(r_plf_funcs_p, 12, message_diag_fn)(
                load_u16(msg + 4), load_u16(msg + 6), source_file, 177);
        } else {
            handler_fn handler =
                SLOT(r_modules_funcs_p, 972, handler_lookup_fn)(msg);

            if (handler == 0) {
                SLOT(r_plf_funcs_p, 16, message_diag_fn)(
                    load_u16(msg + 4), load_u16(msg + 6), source_file, 184);
                SLOT(r_modules_funcs_p, 216, message_fn)(msg);
            } else {
                SLOT(r_modules_funcs_p, 964, message_fn)(msg);
                uint32_t status = handler(load_u16(msg + 4), msg + 12,
                                          load_u16(msg + 6), load_u16(msg + 8));
                SLOT(r_modules_funcs_p, 968, post_handler_fn)(&status, msg);

                switch (status) {
                case 0:
                    SLOT(r_modules_funcs_p, 216, message_fn)(msg);
                    break;
                case 1:
                    break;
                case 2:
                    SLOT(r_modules_funcs_p, 68, push_fn)(ke_env + 8, msg);
                    break;
                default:
                    SLOT(r_plf_funcs_p, 8, status_diag_fn)(0, source_file, 220);
                    break;
                }
            }
        }
    }

    SLOT(r_osi_funcs_p, 20, void_fn)();
    if (*(const u32_alias *)ke_env == 0)
        SLOT(r_modules_funcs_p, 236, event_fn)(3);

    return SLOT(r_osi_funcs_p, 24, return_fn)();
}
