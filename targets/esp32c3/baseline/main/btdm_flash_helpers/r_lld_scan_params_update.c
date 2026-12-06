/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char *lld_scan_env;

extern uint32_t r_lld_read_clock(void);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t value,
                                  uint32_t params);
extern void r_lld_scan_restart(void);

/* Use a distinct C name to keep this an external call to memcpy. */
extern void *scan_params_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

typedef uint32_t scan_word_t __attribute__((__may_alias__));

uint32_t r_lld_scan_params_update(uint32_t duration, uint32_t params,
                                  const void *address)
{
    unsigned char *env = lld_scan_env;
    uint32_t deadline = UINT32_MAX;

    if (env == NULL)
        return 12;

    if (duration != 0) {
        uint32_t now = r_lld_read_clock();
        deadline = (now + (duration << 5)) & UINT32_C(0x0fffffff);
    }

    *(volatile scan_word_t *)(env + 8) = deadline;

    if (address != NULL)
        scan_params_memcpy(env + 14, address, 6);

    r_ble_log_internal_x2(UINT32_C(0x40010152), deadline,
                          (params << 16) | duration);
    r_lld_scan_restart();

    return 0;
}
