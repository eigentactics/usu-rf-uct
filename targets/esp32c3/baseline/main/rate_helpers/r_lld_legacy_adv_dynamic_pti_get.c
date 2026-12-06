/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* RV32 REMU returns the dividend when the divisor is zero. */
static int remainder_is_zero(uint32_t dividend, uint32_t divisor)
{
    return divisor == 0 ? dividend == 0 : dividend % divisor == 0;
}

uint32_t r_lld_legacy_adv_dynamic_pti_get(void *adv, void *pti)
{
    const unsigned char *cfg = bt_rf_coex_cfg_p;
    const volatile unsigned char *event = adv;
    volatile unsigned char *out = pti;

    uint32_t interval = *(const volatile alias_u32 *)(event + 100);
    uint32_t count = event[134];
    const volatile unsigned char *table =
        (const volatile unsigned char *)(uintptr_t)
        *(const volatile alias_u32 *)(cfg + 44);
    uint32_t low = *(const volatile alias_u16 *)(table + 10);
    uint32_t high;
    int copy_all;

    if (interval <= low) {
        copy_all = remainder_is_zero(count, table[7]);
        if (!copy_all) {
            high = *(const volatile alias_u16 *)(table + 12);
            if (interval > high)
                copy_all = remainder_is_zero(count, table[9]);
        }
    } else {
        high = *(const volatile alias_u16 *)(table + 12);
        copy_all = remainder_is_zero(count, table[interval <= high ? 8 : 9]);
    }

    if (copy_all) {
        for (unsigned int i = 0; i < 6; ++i)
            out[i] = table[i];
    } else {
        out[5] = table[6];
    }

    return (uint32_t)(uintptr_t)adv;
}
