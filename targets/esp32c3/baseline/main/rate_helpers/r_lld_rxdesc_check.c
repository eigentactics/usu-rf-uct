/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static uintptr_t rxdesc_base(void)
{
    typedef uintptr_t (*map_fn)(uint32_t);
    return ((map_fn)r_plf_funcs_p[188 / 4])(0x1000u);
}

static uint16_t rxdesc_read16(uintptr_t addr)
{
    return *(volatile uint16_t *)addr;
}

static void rxdesc_write16(uintptr_t addr, uint16_t value)
{
    *(volatile uint16_t *)addr = value;
}

static void rxdesc_report(uint32_t line)
{
    typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
    const volatile uint8_t *env = p_lld_env;
    report_fn report = (report_fn)r_plf_funcs_p[12 / 4];
    uint32_t current = env[216];
    uint32_t pending = env[217];

    report(pending, current, "lld.c", line);
}

uint32_t r_lld_rxdesc_check(uint32_t selector)
{
    typedef uint32_t (*poll_fn)(void);
    volatile uint8_t *env = p_lld_env;
    const uint32_t current = env[216];

    for (;;) {
        env = p_lld_env;
        if (env[257] != 0)
            break;

        uint32_t pending_value = ((poll_fn)r_ip_funcs_p[256 / 4])();
        if (pending_value == 0)
            break;

        env = p_lld_env;
        uint32_t next = ((uint32_t)env[217] + 1u) % 10u;
        env[217] = (uint8_t)next;

        uintptr_t offset = next * 20u;
        uintptr_t base = rxdesc_base();
        if ((rxdesc_read16(base + offset) & 0x8000u) == 0)
            rxdesc_report(1251u);

        env = p_lld_env;
        offset = (uintptr_t)env[217] * 20u;
        base = rxdesc_base();
        if (rxdesc_read16(base + offset + 18u) != 0)
            rxdesc_report(1252u);

        env = p_lld_env;
        offset = (uintptr_t)env[217] * 20u;
        base = rxdesc_base();
        env = p_lld_env;
        rxdesc_write16(base + offset + 18u, (uint16_t)pending_value);

        offset = (uintptr_t)env[217] * 20u;
        base = rxdesc_base();
        typedef uintptr_t (*map_fn)(uint32_t);
        map_fn map_again = (map_fn)r_plf_funcs_p[188 / 4];
        uint16_t status = rxdesc_read16(base + offset);
        base = map_again(0x1000u);
        rxdesc_write16(base + offset, (uint16_t)(status & 0x7fffu));
    }

    uintptr_t offset = (uintptr_t)current * 20u;
    uintptr_t base = rxdesc_base();
    if ((rxdesc_read16(base + offset) & 0x8000u) == 0)
        return 0;

    base = rxdesc_base();
    if ((uint32_t)(rxdesc_read16(base + offset + 12u) >> 11) != selector)
        return 0;

    base = rxdesc_base();
    return 1u - (uint32_t)(rxdesc_read16(base + offset + 2u) >> 15);
}
