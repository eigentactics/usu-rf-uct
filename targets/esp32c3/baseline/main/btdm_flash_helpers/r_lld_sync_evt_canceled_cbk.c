/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the assertion string by relocation only.
 * The link must provide the original .LC0 object, exporting that symbol
 * from lld_sync.o if it is local.
 */
extern const char lld_sync_assert_source[] __asm__("w59_lld_sync_LC0");

extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);
extern void r_assert_param(uint32_t value, uint32_t expected,
                           const char *source, uint32_t line);
extern void r_lld_sync_trunc_ind(uint32_t id);

/* Preserve the raw RV32 a0 result of each original tail call. */
extern uint32_t r_assert_err(uint32_t value, const char *source, uint32_t line);
extern uint32_t r_lld_sync_cleanup(uint32_t id, uint32_t arg);
extern uint32_t r_lld_sync_sched(uint32_t id, uint32_t arg);

typedef uint16_t sync_halfword_t __attribute__((__may_alias__));

uint32_t r_lld_sync_evt_canceled_cbk(void *event)
{
    if (event == 0)
        return r_assert_err(0, lld_sync_assert_source, 1308);

    volatile unsigned char *p = event;

    uint32_t id = p[85];
    uint32_t state = p[91];
    uint32_t value = *(const volatile sync_halfword_t *)(p + 74);
    uint32_t pending = p[99];

    r_ble_log_internal_x2(UINT32_C(0x40450162),
                          value | (id << 16) | (state << 24), pending);

    state = p[91];
    if (state != 0)
        r_assert_param(state, 0, lld_sync_assert_source, 1287);

    if (p[99] == 1) {
        r_lld_sync_trunc_ind(p[85]);
        p[99] = 0;
    }

    state = p[91];
    id = p[85];
    if (state == 2)
        return r_lld_sync_cleanup(id, 0);

    return r_lld_sync_sched(id, 1);
}
