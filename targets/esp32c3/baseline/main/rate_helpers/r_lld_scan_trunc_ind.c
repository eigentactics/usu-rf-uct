/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

extern void *scan_report_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t scan_word_t __attribute__((__may_alias__));

static inline uint32_t scan_load_word(uintptr_t addr)
{
    return *(const scan_word_t *)addr;
}

uint32_t r_lld_scan_trunc_ind(uint32_t index)
{
    typedef void (*scan_update_fn)(void *, uint32_t);
    typedef uint8_t *(*scan_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*scan_send_fn)(void *);

    uintptr_t env = scan_load_word((uintptr_t)lld_scan_env);
    uintptr_t entry = scan_load_word(env + (index << 2));

    ((scan_update_fn)r_ip_funcs_p[984 / 4])((void *)entry, 2);

    uint8_t *report =
        ((scan_alloc_fn)r_modules_funcs_p[200 / 4])(513, 0, 255, 44);

    scan_report_copy(report, (const void *)(entry + 88), 44);
    report[22] = 2;

    env = scan_load_word((uintptr_t)lld_scan_env);
    report[20] = *(const uint8_t *)(env + 13);

    return ((scan_send_fn)r_modules_funcs_p[224 / 4])(report);
}
