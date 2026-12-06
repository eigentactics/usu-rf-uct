/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *volatile lld_rpa_renew_env;
extern volatile uint8_t rwip_prog_delay;

extern uint32_t r_lld_read_clock(void);
extern void r_lld_rpa_renew_instant_cbk(void);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint32_t r_sch_alarm_set(void *alarm);
extern uint32_t r_assert_err(const char *condition, const char *file,
                             uint32_t line);

/* .LC0 of lld.o (the source file name), exported by the archive rewrite. */
extern const char lld_rpa_renew_assert_file[] __asm__("w59_lld_LC0");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_rpa_renew_evt_start_cbk(void *event)
{
    if (lld_rpa_renew_env == 0)
        return r_assert_err(0, lld_rpa_renew_assert_file, 1168);

    uint32_t clock = r_lld_read_clock();
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);

    uint32_t value = *reg;
    *reg = (value & UINT32_C(0xfdffffff)) | UINT32_C(0x02000000);
    value = *reg;
    *reg = (value & UINT32_C(0xfeffffff)) | UINT32_C(0x01000000);

    uint32_t instant =
        (clock + (uint32_t)rwip_prog_delay) & UINT32_C(0x0fffffff);
    unsigned char *base = event;

    *(volatile alias_u32 *)(base + 40) = instant;
    *(volatile alias_u32 *)(base + 44) =
        (uint32_t)(uintptr_t)&r_lld_rpa_renew_instant_cbk;

    r_ble_log_internal_x1(UINT32_C(0x202800cb), instant);
    return r_sch_alarm_set(base + 36);
}
