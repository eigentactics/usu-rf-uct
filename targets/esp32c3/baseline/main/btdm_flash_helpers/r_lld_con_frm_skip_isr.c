/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *lld_con_env[];
extern const volatile uint8_t rwip_priority[];

extern uint32_t r_lld_read_clock(void);
extern void r_sch_arb_remove(void *event, uint32_t flag);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

/* Word-sized declarations preserve the a0 result of the original tail calls. */
extern uint32_t r_lld_con_cleanup(uint32_t link_id, uint32_t flag,
                                  uint32_t reason);
extern uint32_t r_lld_con_sched_hack(uint32_t link_id, uint32_t clock,
                                     uint32_t flag);
extern uint32_t r_assert_err(uint32_t condition, const char *file, uint32_t line);

/*
 * The listing does not include the bytes at .LC0. Define
 * LLD_CON_ASSERT_FILE to the recovered string if exact assertion diagnostics
 * are needed. Neither assertion is reached on valid inputs.
 */
#ifndef LLD_CON_ASSERT_FILE
#define LLD_CON_ASSERT_FILE "lld_con.c"
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_con_frm_skip_isr(uint32_t link_id)
{
    volatile unsigned char *env = lld_con_env[link_id];

    if (env == 0)
        return r_assert_err(0, LLD_CON_ASSERT_FILE, 3554);

    uint32_t clock = r_lld_read_clock();
    uint8_t state = env[143];

    if (state != 1 && state != 2)
        (void)r_assert_err(0, LLD_CON_ASSERT_FILE, 3528);

    r_sch_arb_remove((void *)env, 1);

    if (env[143] == 2) {
        r_ble_log_internal_x1(UINT32_C(0x40030112), link_id);
        return r_lld_con_cleanup(link_id, 1, 22);
    }

    volatile alias_u32 *anchor = (volatile alias_u32 *)(env + 72);
    uint32_t old_anchor = *anchor;
    uint32_t interval = *(volatile alias_u32 *)(env + 100);
    uint32_t sched_link_id = env[142];

    *anchor = (old_anchor + interval) & UINT32_C(0x0fffffff);

    volatile alias_u16 *counter = (volatile alias_u16 *)(env + 126);
    uint16_t old_counter = *counter;
    uint8_t priority_increment = rwip_priority[9];

    *counter = (uint16_t)(old_counter + 1u);
    env[22] = (uint8_t)(env[22] + priority_increment);

    return r_lld_con_sched_hack(sched_link_id, clock, 0);
}
