/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_btdm_env[12];

typedef uint32_t coex_word_t __attribute__((__may_alias__));

uint32_t coex_schm_ble_scan_stop_interval_num_get(
    uint32_t interval, uint32_t threshold, uint32_t reference, void *out)
{
    const uint32_t timestamp =
        *(const volatile coex_word_t *)(coex_schm_btdm_env + 8);
    uint32_t delta = (timestamp - reference) & UINT32_C(0x0fffffff);
    if (delta > UINT32_C(0x08000000))
        delta = 0;

    const uint32_t divisor = interval << 1;
    uint32_t quotient;
    uint32_t remainder;

    if (divisor == 0) {
        /* RV32 DIV and REM results for a zero divisor. */
        quotient = UINT32_MAX;
        remainder = delta;
    } else {
        /* The shifted divisor is interpreted as signed by DIV and REM. */
        const uint32_t negative = divisor >> 31;
        const uint32_t magnitude = negative ? 0u - divisor : divisor;
        quotient = delta / magnitude;
        remainder = delta % magnitude;
        if (negative)
            quotient = 0u - quotient;
    }

    uint32_t residual = remainder >> 1;
    if (residual >= threshold) {
        ++quotient;
        residual = 0;
    }

    *(volatile coex_word_t *)out = residual;
    return quotient & UINT32_C(0xff);
}
