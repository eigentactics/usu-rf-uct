/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this symbol to the original lld_scan.o assertion string (.LC0).
 * The disassembly identifies the relocation but does not contain the
 * string bytes. Export an alias for it or supply an identical string.
 */
extern const char lld_scan_assert_file[] __asm__("w59_lld_scan_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern unsigned char *const volatile *volatile lld_scan_env;
extern const volatile unsigned char rwip_priority[];

extern uint32_t r_lld_read_clock(void);
extern uint32_t r_lld_scan_end(uint32_t clock);
extern void r_sch_arb_remove(void *event, uint32_t flag);
extern const volatile unsigned char *r_sdk_config_get_opts_ext(void);
extern uint32_t r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t id, uint32_t value);
extern void r_lld_scan_trunc_ind(uint32_t index);
extern uint32_t r_sch_arb_insert(void *event);
extern uint32_t r_lld_scan_sched(uint32_t index, uint32_t clock, uint32_t flag);

#define BYTE_AT(p, n) (*(volatile unsigned char *)((p) + (n)))
#define HALF_AT(p, n) (*(volatile alias_u16 *)((p) + (n)))
#define WORD_AT(p, n) (*(volatile alias_u32 *)((p) + (n)))

/* The return type models the outgoing RV32 a0 register. */
uint32_t r_lld_scan_frm_skip_isr(uint32_t index)
{
    unsigned char *const volatile *table = lld_scan_env;
    if (table == 0)
        return r_assert_err(0, lld_scan_assert_file, 0xa61);

    unsigned char *scan = table[index];
    if (scan == 0)
        return r_assert_err(0, lld_scan_assert_file, 0xa61);

    uint32_t now = r_lld_read_clock();
    unsigned char state = BYTE_AT(scan, 60);
    BYTE_AT(scan, 60) = 0;

    if (state == 2)
        return r_lld_scan_end(now);

    r_sch_arb_remove(scan, 1);

    if (BYTE_AT(scan, 61) == 3) {
        const volatile unsigned char *opts = r_sdk_config_get_opts_ext();
        if (opts[24] == 0)
            (void)r_assert_err(0, lld_scan_assert_file, 0xa3c);

        r_ble_log_internal_x1(UINT32_C(0x4041014d), index);
        r_lld_scan_trunc_ind(index);
        BYTE_AT(scan, 61) = 0;
    }

    uint32_t previous = WORD_AT(scan, 40);
    uint32_t interval = HALF_AT(scan, 48);
    if (((now - previous) & UINT32_C(0x0fffffff)) >= (interval << 1)) {
        uint32_t increment = rwip_priority[1];
        uint32_t priority = BYTE_AT(scan, 22);
        if (priority + increment > 255)
            (void)r_assert_err(0, lld_scan_assert_file, 0xa47);

        priority = BYTE_AT(scan, 22);
        WORD_AT(scan, 40) = now;
        BYTE_AT(scan, 22) = (unsigned char)(priority + increment);
    }

    if (BYTE_AT(scan, 62) == 1) {
        BYTE_AT(scan, 62) = 0;
        return r_lld_scan_sched(index, now, 1);
    }

    if (r_sch_arb_insert(scan) != 0)
        return r_assert_err(0, lld_scan_assert_file, 0xa53);

    return 0;
}
