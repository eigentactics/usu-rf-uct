/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t g_conflict_elt[];

static uint16_t read_le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t read_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

struct conflict_args {
    uint32_t word0;
    uint32_t word4;
    uint32_t word8;
    uint16_t half12;
};

typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*check_fn)(uint32_t, uint32_t, uint32_t,
                             struct conflict_args *);
typedef uint32_t (*conflict_fn)(uint16_t);

uint32_t r_sch_plan_conflict_check(void *element)
{
    const unsigned char *current = element;
    struct conflict_args args;

    if (read_le32(current + 12) == 0) {
        assert_fn report = (assert_fn)r_plf_funcs_p[8 / 4];
        report(0, "sch_plan.c", 94);
    }

    args.word0 = read_le32(current + 4);
    args.word4 = read_le32(current + 12);
    args.half12 = read_le16(current + 20);
    args.word8 = read_le32(current + 8);

    check_fn check = (check_fn)r_ip_funcs_p[1772 / 4];
    uint32_t result = check(1, 0, 0, &args);
    if (result != 3)
        return result;

    const unsigned char *other =
        (const unsigned char *)(uintptr_t)read_le32(g_conflict_elt);
    if (other == 0)
        return result;

    uint32_t current_callback = read_le32(current + 24);
    uint32_t other_callback = read_le32(other + 24);

    if (current_callback == 0) {
        if (other_callback == 0)
            return result;
        current = other;
    } else if (other_callback != 0 && current[22] < other[22]) {
        current = other;
    }

    conflict_fn callback = (conflict_fn)(uintptr_t)read_le32(current + 24);
    return callback(read_le16(current + 20));
}
