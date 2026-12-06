/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Link .LC0 to the original assertion string. The disassembly identifies
 * the relocation target but does not include the string's bytes. If .LC0
 * is local to lld_con.o, expose it when linking this replacement.
 */
extern const char assertion_file[] __asm__("w59_lld_con_LC0");

extern uint32_t r_lld_read_clock(void);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern uintptr_t r_assert_err(uint32_t, const char *, uint32_t);
extern void r_lld_con_sched_hack(uint32_t, uint32_t, uint32_t);

extern const volatile unsigned char rwip_priority[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern volatile alias_u32 lld_con_env[];

/* uintptr_t preserves the observable RV32 a0 value on both paths. */
__attribute__((section(".iram1.5")))
uintptr_t r_lld_con_evt_canceled_cbk_hack(void *arg)
{
    if (arg == 0)
        return r_assert_err(0, assertion_file, 0xd2d);

    volatile unsigned char *env = arg;
    const uint32_t now = r_lld_read_clock();
    const uint32_t logged_priority = env[22];
    const uint32_t saved_state = env[143];
    const uint32_t saved_link_id = env[142];

    r_ble_log_internal_x1(0x40430110u,
                         (logged_priority << 16) |
                         (saved_state << 8) |
                         saved_link_id);

    const uint32_t state = env[143];
    if ((state & 0xfdu) != 0)
        r_assert_param(saved_link_id, state, assertion_file, 0xd19);

    volatile alias_u32 *anchor = (volatile alias_u32 *)(env + 72);
    const uint32_t old_anchor = *anchor;
    const uint32_t interval = *(volatile alias_u32 *)(env + 100);
    const uint32_t link_id = env[142];
    *anchor = (old_anchor + interval) & 0x0fffffffu;

    volatile alias_u16 *counter = (volatile alias_u16 *)(env + 126);
    const uint16_t old_counter = *counter;
    const uint32_t priority_increment = rwip_priority[9];
    *counter = (uint16_t)(old_counter + 1u);
    env[22] = (unsigned char)(env[22] + priority_increment);

    r_lld_con_sched_hack(link_id, now, 0);

    volatile alias_u32 *slot = &lld_con_env[saved_link_id];
    if (*slot != 0 && saved_state == 2)
        env[143] = (unsigned char)saved_state;

    return (uintptr_t)slot;
}
