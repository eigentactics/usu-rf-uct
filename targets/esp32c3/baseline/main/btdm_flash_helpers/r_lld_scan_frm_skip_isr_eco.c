/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this name to the original counter storage, not a new array.
 * If .LANCHOR3 is local to lld_scan.o, expose a link-visible alias
 * for it and define LLD_SCAN_COUNTER_SYMBOL to that alias's name.
 */
#ifndef LLD_SCAN_COUNTER_SYMBOL
#define LLD_SCAN_COUNTER_SYMBOL "w59_lld_scan_LANCHOR3"
#endif

extern volatile uint8_t lld_scan_skip_counters[]
    __asm__(LLD_SCAN_COUNTER_SYMBOL);

extern void *volatile lld_scan_env;
extern uint32_t r_lld_read_clock(void);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);

/* Model the value left in RV32 register a0 by these calls. */
extern uintptr_t r_lld_scan_frm_skip_isr(uint32_t);
extern uintptr_t r_lld_ext_scan_dynamic_pti_reset(void *);

typedef uint32_t __attribute__((__may_alias__)) scan_word_t;

static uintptr_t scan_slot(uintptr_t env, uint32_t index)
{
    return *(const volatile scan_word_t *)(env + (index << 2));
}

uintptr_t r_lld_scan_frm_skip_isr_eco(uint32_t index)
{
    uintptr_t env = (uintptr_t)lld_scan_env;
    int check_reset = 0;

    if (env != 0) {
        uintptr_t scan = scan_slot(env, index);

        if (scan != 0) {
            volatile uint8_t *counter = &lld_scan_skip_counters[index];
            uint8_t count = *counter;
            uint8_t state = *(const volatile uint8_t *)(scan + 61u);

            count = (uint8_t)(count + 1u);
            *counter = count;
            check_reset = (state == 1u);

            uint32_t delay = (uint32_t)count << 2;
            if (delay > 32u)
                delay = 32u;

            uint32_t clock = r_lld_read_clock();
            uint32_t next = (clock + delay) & UINT32_C(0x0ffffffe);
            uint32_t logged_count = *counter;
            uint32_t field = *(const volatile uint8_t *)(scan + 22u);

            *(volatile scan_word_t *)(scan + 4u) = next;
            r_ble_log_internal_x3(UINT32_C(0x4041013e), delay, next,
                                  (field << 16) | (logged_count << 8) | index);
        }
    }

    uintptr_t result = r_lld_scan_frm_skip_isr(index);

    if (!check_reset)
        return result;

    env = (uintptr_t)lld_scan_env;
    if (env == 0)
        return result;

    /* This load replaces a0 even if the reset call is not taken. */
    uintptr_t scan = scan_slot(env, index);
    if (scan == 0)
        return 0;
    if (*(const volatile uint8_t *)(env + 23u) == 0)
        return scan;

    return r_lld_ext_scan_dynamic_pti_reset((void *)scan);
}
