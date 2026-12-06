/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_callback_t)(void);

struct osi_event_table {
    uint32_t reserved[5];
    osi_callback_t enter_critical;
    osi_callback_t leave_critical;
};

_Static_assert(offsetof(struct osi_event_table, enter_critical) == 20,
               "Unexpected OSI entry callback offset");
_Static_assert(offsetof(struct osi_event_table, leave_critical) == 24,
               "Unexpected OSI exit callback offset");

extern const struct osi_event_table *volatile r_osi_funcs_p;
extern volatile uint32_t ke_event_env;
extern uint32_t r_ble_log_internal_x1(uint32_t code, uint32_t event);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ke_event.c", .LC0 of ke_event.o, exported by the archive rewrite. */
extern const char ke_event_file[] __asm__("w59_ke_event_LC0");

uint32_t r_ke_event_clear(uint32_t event)
{
    if (event > 14u)
        r_assert_param(event, 0, ke_event_file, 133);

    r_osi_funcs_p->enter_critical();

    if (event <= 14u) {
        uint32_t pending = ke_event_env;
        ke_event_env = pending & ~(UINT32_C(1) << event);
    }

    r_osi_funcs_p->leave_critical();
    return r_ble_log_internal_x1(UINT32_C(0x200a0232), event);
}
