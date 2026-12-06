/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*clock_fn)(uint32_t);
typedef void (*update_fn)(volatile uint8_t *, uint32_t);
typedef uint32_t (*event_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_frm_skip_isr(uint32_t link_id)
{
    uintptr_t slot = (uintptr_t)lld_con_env + (link_id << 2);
    volatile uint8_t *env =
        (volatile uint8_t *)(uintptr_t)*(const volatile word32 *)slot;

    if (env == 0)
        return ((report_fn)r_plf_funcs_p[2])(0, "lld_con.c", 3554);

    uint32_t clock = ((clock_fn)r_ip_funcs_p[153])(link_id);
    if ((uint8_t)(env[143] - 1u) > 1u)
        (void)((report_fn)r_plf_funcs_p[2])(0, "lld_con.c", 3528);

    ((update_fn)r_ip_funcs_p[430])(env, 1);

    if (env[143] == 2u)
        return ((event_fn)r_ip_funcs_p[200])(link_id, 1, 22);

    volatile word32 *anchor = (volatile word32 *)(env + 72);
    uint32_t old_anchor = *anchor;
    uint32_t interval = *(const volatile word32 *)(env + 100);
    uint32_t event_id = env[142];
    *anchor = (old_anchor + interval) & UINT32_C(0x0fffffff);

    volatile word16 *counter = (volatile word16 *)(env + 126);
    uint16_t old_count = *counter;
    uint8_t priority_step = ((const volatile uint8_t *)rwip_priority)[9];
    *counter = (uint16_t)(old_count + 1u);
    env[22] = (uint8_t)(env[22] + priority_step);

    return ((event_fn)r_ip_funcs_p[234])(event_id, clock, 0);
}
