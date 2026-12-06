/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void *(*get_context_fn)(uint32_t);
typedef void (*context_fn)(void *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_values_fn)(uint32_t, uint32_t, const char *, uint32_t);

static const char source_file[] = "llc_con_upd.c";

static uint32_t load_word(const void *base, size_t offset)
{
    return *(const alias_u32 *)((const unsigned char *)base + offset);
}

static uint32_t load_offset(const void *param)
{
    return *(const alias_u16 *)param;
}

static void report_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, source_file, line);
}

static uint32_t remu(uint32_t value, uint32_t divisor)
{
    return divisor != 0 ? value % divisor : value;
}

uint32_t lld_con_offset_upd_ind_handler(void *unused, uint32_t param_word,
                                       uint32_t task_id)
{
    (void)unused;

    uint32_t link_id = task_id >> 8;
    const void *param = (const void *)(uintptr_t)param_word;
    void *context = ((get_context_fn)r_ip_funcs_p[1264 / 4])(link_id);

    if (load_word(llc_env, link_id * 4u) == 0)
        report_assert(1777);
    if (context == NULL)
        report_assert(1778);
    if (load_word(context, 4) == 0)
        report_assert(1779);

    uint32_t requested = load_offset(param);
    uint32_t interval = load_word(context, 4);
    if (requested >= interval) {
        ((assert_values_fn)r_plf_funcs_p[12 / 4])(
            requested, interval, source_file, 1780);
    }

    uint32_t next = load_word(context, 8) + 1u;
    interval = load_word(context, 4);
    if (interval == 0)
        report_assert(148);

    uint32_t expected = remu(next, interval);
    if (load_offset(param) != expected) {
        ((context_fn)r_ip_funcs_p[1780 / 4])(context);

        requested = load_offset(param);
        interval = load_word(context, 4);
        uint32_t adjusted = requested - 1u + interval;
        if (interval == 0)
            report_assert(148);
        adjusted = remu(adjusted, interval);

        context_fn finish = (context_fn)r_ip_funcs_p[1788 / 4];
        *(alias_u32 *)((unsigned char *)context + 8) = adjusted;
        finish(context);
    }

    return 0;
}
