/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*osi_hook_t)(void);
typedef void (*assert_hook_t)(uint32_t, const char *, uint32_t);

uint32_t r_lld_con_activity_act_offset_compute(uint32_t activity,
                                               uint32_t event,
                                               uint32_t interval,
                                               uint32_t first_addr,
                                               uint32_t second_addr)
{
    uint32_t event_ref = 0;
    uint32_t event_step = 0;
    uint32_t clock_ref = 0;
    uint32_t fine_ref = 0;

    ((osi_hook_t)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_con_env + (activity << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;
    if (env != 0) {
        uint32_t event_base = *(const volatile alias_u16 *)(env + 124u);
        uint32_t event_delta = *(const volatile alias_u16 *)(env + 126u);
        event_step = *(const volatile alias_u32 *)(env + 100u);
        clock_ref = *(const volatile alias_u32 *)(env + 72u);
        fine_ref = *(const volatile alias_u16 *)(env + 110u);
        event_ref = (event_base + event_delta) & 0xffffu;
    }

    ((osi_hook_t)r_osi_funcs_p[6])();

    uint32_t delta = event_ref - event;
    if ((int32_t)delta <= 32768)
        delta = 0u - delta;
    delta = ((delta & 0xffffu) ^ 0x8000u) - 0x8000u;

    volatile alias_u32 *first = (volatile alias_u32 *)(uintptr_t)first_addr;
    volatile alias_u32 *second = (volatile alias_u32 *)(uintptr_t)second_addr;
    uint32_t fine_slots = ((*first << 1) + fine_ref) / 625u;
    uint32_t clock = (delta * event_step + clock_ref) & 0x0fffffffu;
    uint32_t total = clock + fine_slots;
    uint32_t half_slots = (total & 0x0fffffffu) >> 1;
    uint32_t divisor = interval << 1;

    if (interval == 0)
        ((assert_hook_t)r_plf_funcs_p[2])(0, "lld_con.c", 148);

    /* RV32 REMU returns the dividend when the divisor is zero. */
    uint32_t offset = divisor != 0 ? half_slots % divisor : half_slots;
    uint32_t slots = ((total & 0x0ffffffeu) - clock) & 0x0fffffffu;
    int32_t fine_delta = (int32_t)(slots * 625u - fine_ref);
    int32_t correction = (fine_delta > 0 ? fine_delta + 1 : fine_delta - 1) / 2;

    *first = *first - (uint32_t)correction;
    *second = *second - (uint32_t)correction;
    return offset & 0xffffu;
}
