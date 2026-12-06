/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_priority[];
extern uint8_t lld_con_env[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_con_evt_canceled_cbk_hack(uint32_t arg)
{
    if (arg == 0) {
        typedef uint32_t (*null_cb_t)(uint32_t, const char *, uint32_t);
        return ((null_cb_t)(uintptr_t)r_plf_funcs_p[2])(0, "lld_con.c", 0xd2d);
    }

    volatile uint8_t *evt = (volatile uint8_t *)(uintptr_t)arg;
    typedef uint32_t (*first_cb_t)(uint32_t);
    uint32_t first_result =
        ((first_cb_t)(uintptr_t)r_ip_funcs_p[153])(arg);

    uint8_t state = evt[143];
    uint8_t link_id = evt[142];
    if ((state & 0xfdu) != 0) {
        typedef void (*warn_cb_t)(uint32_t, uint32_t, const char *, uint32_t);
        ((warn_cb_t)(uintptr_t)r_plf_funcs_p[3])(link_id, state, "lld_con.c", 0xd19);
    }

    volatile alias_u32 *time = (volatile alias_u32 *)(evt + 72);
    uint32_t old_time = *time;
    uint32_t increment = *(volatile alias_u32 *)(evt + 100);
    uint8_t current_link_id = evt[142];
    *time = (old_time + increment) & UINT32_C(0x0fffffff);

    volatile alias_u16 *counter = (volatile alias_u16 *)(evt + 126);
    uint16_t old_count = *counter;
    uint8_t priority_increment = ((volatile uint8_t *)rwip_priority)[9];
    *counter = (uint16_t)(old_count + 1u);
    evt[22] = (uint8_t)(evt[22] + priority_increment);

    typedef void (*next_cb_t)(uint32_t, uint32_t, uint32_t);
    ((next_cb_t)(uintptr_t)r_ip_funcs_p[234])(current_link_id, first_result, 0);

    uint8_t *slot = lld_con_env + 4u * link_id;
    if (*(volatile alias_u32 *)slot != 0 && state == 2)
        evt[143] = state;

    return (uint32_t)(uintptr_t)slot;
}
