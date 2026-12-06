/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t llc_env[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void *(*lookup_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef const uint8_t *(*config_fn)(void);
typedef void (*update_fn)(void *);

static void report_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "llc_con_upd.c", line);
}

uint32_t lld_con_estab_ind_handler_hack(void *unused, uint32_t param,
                                      uint32_t task_id)
{
    (void)unused;

    uint32_t link_id = task_id >> 8;
    uint8_t *state = ((lookup_fn)r_ip_funcs_p[1264 / 4])(link_id);
    const volatile alias_u16 *index =
        (const volatile alias_u16 *)(uintptr_t)param;

    if (*(const volatile alias_u32 *)(llc_env + 4u * link_id) == 0)
        report_assert(240);
    if (state == 0)
        report_assert(241);
    if (*(const volatile alias_u32 *)(state + 4) == 0)
        report_assert(242);

    uint32_t value = *index;
    if (value >= *(const volatile alias_u32 *)(state + 4))
        report_assert(243);

    value = *index;
    uint32_t period = *(const volatile alias_u32 *)(state + 4);
    uint32_t offset = value - 1u + period;
    if (period == 0)
        report_assert(148);
    else
        offset %= period;

    config_fn get_config = (config_fn)r_plf_funcs_p[240 / 4];
    *(volatile alias_u32 *)(state + 8) = offset;

    const volatile uint8_t *config = get_config();
    *(volatile alias_u32 *)(state + 12) = (uint32_t)config[16] + 3u;

    get_config = (config_fn)r_plf_funcs_p[240 / 4];
    config = get_config();
    *(volatile alias_u32 *)(state + 16) = (uint32_t)config[16] + 3u;

    ((update_fn)r_ip_funcs_p[1788 / 4])(state);
    return 0;
}
