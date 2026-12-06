/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*reference_fn)(uint32_t, void *);
typedef uint32_t (*planner_fn)(void *);
typedef int32_t (*offset_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

struct fixed_request {
    uint32_t interval;
    uint32_t duration;
    uint32_t offset;
    uint16_t link_id;
};

struct range_request {
    uint32_t interval_min;
    uint32_t interval_max;
    uint32_t duration_min;
    uint32_t duration_max;
    uint16_t link_id;
    uint8_t periodicity;
    uint8_t parity;
    uint32_t interval;
    uint32_t offset;
};

static uint32_t read_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t read_le32(const unsigned char *p)
{
    return read_le16(p) | (read_le16(p + 2) << 16);
}

static void write_le16(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
}

static void report_zero_interval(void)
{
    ((assert_fn)(uintptr_t)r_plf_funcs_p[8 / 4])(0, "llc_con_upd.c", 148);
}

static uint32_t rv32_remu(uint32_t dividend, uint32_t divisor)
{
    return divisor != 0 ? dividend % divisor : dividend;
}

uint32_t r_llc_pref_param_compute(uint32_t link_id, void *parameters)
{
    unsigned char *p = parameters;
    const unsigned char *env = (const unsigned char *)(uintptr_t)
        read_le32(llc_env + (link_id << 2));
    _Alignas(16) struct {
        struct fixed_request fixed;
        struct range_request range;
    } req;

    uint32_t reference =
        ((reference_fn)(uintptr_t)r_ip_funcs_p[884 / 4])(link_id, parameters);

    req.range.interval_min = read_le16(p + 8) << 1;
    uint32_t interval_max = read_le16(p + 10) << 1;
    req.range.interval_max = interval_max;

    uint32_t duration = read_le16(p + 16);
    req.range.duration_min = duration < 2 ? 2 : duration;
    duration = read_le16(p + 18);
    req.range.duration_max = duration < 2 ? 2 : duration;

    req.range.link_id = (uint16_t)link_id;
    req.range.periodicity = (uint8_t)((uint32_t)p[39] << 1);
    p[39] = 1;

    if ((read_le16(env + 66) & 1u) == 0) {
        uint32_t dividend = reference + (interval_max - 1u);
        if (interval_max == 0)
            report_zero_interval();
        reference = rv32_remu(dividend, interval_max);
        req.range.duration_min += 3;
        req.range.duration_max += 3;
    }

    req.range.parity = (uint8_t)(reference & 1u);

    if (p[45] == 0 && p[46] == 0) {
        uint32_t preferred_offset = read_le16(p + 22);
        if ((uint16_t)(preferred_offset - 1u) <= 0xfffdu) {
            uint32_t interval = read_le16(p + 8) << 1;
            req.fixed.duration = req.range.duration_min;
            req.fixed.interval = interval;
            req.fixed.link_id = req.range.link_id;

            uint32_t dividend = (preferred_offset << 1) + reference;
            if (interval == 0)
                report_zero_interval();

            planner_fn check = (planner_fn)(uintptr_t)r_ip_funcs_p[1752 / 4];
            req.fixed.offset = rv32_remu(dividend, interval);
            if (check(&req.fixed) == 0) {
                write_le16(p + 42, read_le16(p + 22));
                write_le16(p + 40, req.fixed.interval >> 1);
                return 0;
            }
        }
    }

    uint32_t status =
        ((planner_fn)(uintptr_t)r_ip_funcs_p[1784 / 4])(&req.range);
    if (status != 0) {
        uint32_t interval = read_le16(p + 10);
        write_le16(p + 42, 0);
        write_le16(p + 40, interval);
        return status;
    }

    uint32_t flags = read_le16(env + 66);
    uint32_t offset = req.range.offset;
    if ((flags & 1u) == 0) {
        uint32_t interval = req.range.interval;
        offset += 1;
        if (interval == 0)
            report_zero_interval();
        offset = rv32_remu(offset, interval);
    }

    uint32_t interval_arg = (uint16_t)(req.range.interval >> 1);
    offset_fn convert = (offset_fn)(uintptr_t)r_ip_funcs_p[792 / 4];
    uint32_t event = read_le16(p + 20);
    int32_t result = convert(link_id, event, interval_arg, (uint16_t)offset, 0);
    int32_t quotient = result / 1250;
    uint32_t interval = req.range.interval;
    write_le16(p + 42, (uint32_t)quotient);
    write_le16(p + 40, interval >> 1);
    return (uint32_t)quotient;
}
