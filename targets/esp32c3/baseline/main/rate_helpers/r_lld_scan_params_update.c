/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;

extern void *scan_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint32_t (*scan_clock_fn)(void);
typedef void (*scan_notify_fn)(void);

uint32_t r_lld_scan_params_update(uint32_t duration, uint32_t unused,
                                  uint32_t address)
{
    uint8_t *env = (uint8_t *)(uintptr_t)
        *(const scan_word_t *)(const void *)lld_scan_env;
    (void)unused;

    if (env == NULL)
        return 12;

    uint32_t deadline = UINT32_MAX;
    if (duration != 0) {
        scan_clock_fn read_clock = (scan_clock_fn)r_ip_funcs_p[612 / 4];
        deadline = ((duration << 5) + read_clock()) & UINT32_C(0x0fffffff);
    }

    *(scan_word_t *)(void *)(env + 8) = deadline;

    if (address != 0)
        scan_copy(env + 14, (const void *)(uintptr_t)address, 6);

    ((scan_notify_fn)r_ip_funcs_p[1068 / 4])();
    return 0;
}
