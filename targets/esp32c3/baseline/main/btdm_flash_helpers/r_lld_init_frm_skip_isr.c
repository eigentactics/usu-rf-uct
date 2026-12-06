/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The return types below model the RV32 a0 register at the call boundary,
 * rather than claiming to reproduce the original source-level prototypes.
 * In particular, the jump to r_lld_init_end leaves a0 as returned by the
 * logging call.
 */
extern uint32_t r_lld_read_clock(void);
extern uint32_t r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_init_end(uint32_t);
extern void r_sch_arb_remove(void *, uint32_t);
extern uint32_t r_sch_arb_insert(void *);
extern uint32_t r_lld_init_sched(uint32_t, uint32_t, uint32_t);
extern uint32_t r_assert_err(uint32_t, const char *, uint32_t);

extern uint8_t *volatile *volatile lld_init_env;
extern const volatile uint8_t rwip_priority[];

/*
 * The disassembly identifies the assertion string only as the local symbol
 * .LC0. Define LLD_INIT_ASSERT_FILE as the recovered string literal, or
 * supply its exact contents under the external symbol below.
 */
#ifndef LLD_INIT_ASSERT_FILE
extern const char r_lld_init_frm_skip_isr_lc0[] __asm__("w59_lld_init_LC0");
#define LLD_INIT_ASSERT_FILE r_lld_init_frm_skip_isr_lc0
#endif

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

uint32_t r_lld_init_frm_skip_isr(uint32_t index)
{
    uint8_t *volatile *table = lld_init_env;
    if (table == 0)
        return r_assert_err(0, LLD_INIT_ASSERT_FILE, 1339);

    uint8_t *entry = table[index];
    if (entry == 0)
        return r_assert_err(0, LLD_INIT_ASSERT_FILE, 1339);

    volatile uint8_t *bytes = entry;
    uint32_t now = r_lld_read_clock();
    uint32_t logged_state = bytes[49];
    uint32_t logged_detail = bytes[82];
    uint32_t log_a0 = r_ble_log_internal_x2(
        UINT32_C(0x40420128), now, (logged_state << 8) | logged_detail);

    uint8_t state = bytes[49];
    bytes[49] = 0;
    if (state == 2)
        return r_lld_init_end(log_a0);

    r_sch_arb_remove(entry, 1);

    volatile alias_u32 *timestamp = (volatile alias_u32 *)(entry + 40);
    uint32_t previous = *timestamp;
    uint32_t interval = *(const volatile alias_u16 *)(entry + 44);

    if (((now - previous) & UINT32_C(0x0fffffff)) >= (interval << 1)) {
        uint32_t increment = rwip_priority[7];
        if ((uint32_t)bytes[22] + increment > UINT32_C(255))
            (void)r_assert_err(0, LLD_INIT_ASSERT_FILE, 1313);

        uint32_t priority = bytes[22];
        *timestamp = now;
        bytes[22] = (uint8_t)(priority + increment);
    }

    if (bytes[61] == 1) {
        bytes[61] = 0;
        return r_lld_init_sched(index, now, 1);
    }

    if (r_sch_arb_insert(entry) != 0)
        return r_assert_err(0, LLD_INIT_ASSERT_FILE, 1325);

    return 0;
}
