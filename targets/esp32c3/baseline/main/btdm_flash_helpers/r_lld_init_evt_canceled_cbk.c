/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not include the contents of lld_init.o's local .LC0.
 * Bind this symbol to that exact object when linking the replacement. Export
 * an alias from the original object if assertion-string pointer identity
 * must be preserved.
 */
extern const char r_lld_init_evt_canceled_cbk_lc0[] __asm__("w59_lld_init_LC0");

extern const volatile uint8_t rwip_priority[];
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_lld_read_clock(void);
extern uint32_t r_sch_arb_insert(void *evt);

/* Register-level declarations: the tail calls forward the callee's a0. */
extern uint32_t r_assert_err(uint32_t condition, const char *file,
                             uint32_t line);
extern uint32_t r_assert_param(uint32_t value, uint32_t param,
                               const char *file, uint32_t line);
extern uint32_t r_lld_init_sched(uint32_t id, uint32_t clock,
                                 uint32_t reschedule);

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

uint32_t r_lld_init_evt_canceled_cbk(void *evt)
{
    if (evt == 0)
        return r_assert_err(0, r_lld_init_evt_canceled_cbk_lc0, 1521);

    volatile uint8_t *const bytes = evt;
    const uint32_t state = bytes[49];
    const uint32_t priority = bytes[22];
    const uint32_t log_byte = bytes[82];

    r_ble_log_internal_x1(UINT32_C(0x4042012a),
                          (priority << 16) | (state << 8) | log_byte);

    const uint32_t current_state = bytes[49];
    if (current_state != 0) {
        const uint32_t id = bytes[81];
        return r_assert_param(current_state, id,
                              r_lld_init_evt_canceled_cbk_lc0, 1516);
    }

    const uint32_t now = r_lld_read_clock();
    volatile alias_u32 *const timestamp =
        (volatile alias_u32 *)(bytes + 40);
    const uint32_t previous = *timestamp;
    const uint32_t interval = *(const volatile alias_u16 *)(bytes + 44);

    if (((now - previous) & UINT32_C(0x0fffffff)) >= (interval << 1)) {
        const uint32_t increment = rwip_priority[7];

        if ((uint32_t)bytes[22] + increment > UINT32_C(255))
            (void)r_assert_err(0, r_lld_init_evt_canceled_cbk_lc0, 1491);

        const uint32_t current_priority = bytes[22];
        *timestamp = now;
        bytes[22] = (uint8_t)(current_priority + increment);
    }

    if (bytes[61] == 1) {
        bytes[61] = 0;
        const uint32_t id = bytes[81];
        return r_lld_init_sched(id, now, 1);
    }

    if (r_sch_arb_insert(evt) != 0)
        return r_assert_err(0, r_lld_init_evt_canceled_cbk_lc0, 1503);

    return 0;
}
