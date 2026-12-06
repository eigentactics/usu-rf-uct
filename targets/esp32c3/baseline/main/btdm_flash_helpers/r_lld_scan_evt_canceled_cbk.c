/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this symbol to the original lld_scan.o's .LC0. The disassembly
 * supplies the relocation but not the literal's contents, and the local
 * .LC0 symbol is not directly linkable from a separate translation unit.
 */
extern const char r_lld_scan_evt_canceled_cbk_lc0[] __asm__("w59_lld_scan_LC0");

extern const uint8_t rwip_priority[];
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_lld_read_clock(void);
extern const void *r_sdk_config_get_opts_ext(void);
extern void r_lld_scan_trunc_ind(uint32_t index);
extern uint32_t r_sch_arb_insert(void *event);

/* These declarations expose the raw RV32 a0 values on the tail-call paths. */
extern uint32_t r_assert_err(uint32_t value, const char *file, uint32_t line);
extern uint32_t r_assert_param(uint32_t value, uint32_t index,
                               const char *file, uint32_t line);
extern uint32_t r_lld_scan_sched(uint32_t index, uint32_t clock,
                                 uint32_t flag);

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

uint32_t r_lld_scan_evt_canceled_cbk(void *event)
{
    const char *const file = r_lld_scan_evt_canceled_cbk_lc0;

    if (!event)
        return r_assert_err(0, file, 0xb10);

    volatile uint8_t *const p = event;
    uint32_t state = p[60];
    uint32_t mode = p[61];
    uint32_t index = p[64];

    r_ble_log_internal_x1(0x4041014eu,
                          (mode << 16) | (state << 8) | index);

    state = p[60];
    if (state != 0)
        return r_assert_param(state, p[64], file, 0xb0b);

    uint32_t now = r_lld_read_clock();
    if (p[61] == 3) {
        const volatile uint8_t *opts = r_sdk_config_get_opts_ext();
        if (opts[24] == 0)
            (void)r_assert_err(0, file, 0xae7);

        r_ble_log_internal_x1(0x4041014fu, p[64]);
        r_lld_scan_trunc_ind(p[64]);
        p[61] = 0;
    }

    volatile scan_u32 *const last_clock = (volatile scan_u32 *)(p + 40);
    uint32_t then = *last_clock;
    uint32_t interval = *(const volatile scan_u16 *)(p + 48);

    if (((now - then) & 0x0fffffffu) >= (interval << 1)) {
        uint32_t step = ((const volatile uint8_t *)rwip_priority)[1];
        uint32_t priority = p[22];
        if (priority + step > 255u)
            (void)r_assert_err(0, file, 0xaf2);

        priority = p[22];
        *last_clock = now;
        p[22] = (uint8_t)(priority + step);
    }

    if (p[62] == 1) {
        p[62] = 0;
        return r_lld_scan_sched(p[64], now, 1);
    }

    if (r_sch_arb_insert(event) != 0)
        return r_assert_err(0, file, 0xafe);

    return 0;
}
