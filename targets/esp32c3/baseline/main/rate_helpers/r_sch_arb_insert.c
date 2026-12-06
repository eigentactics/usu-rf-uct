/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_prog_delay[];
extern uint8_t sch_arb_env[];

typedef uint32_t arb_word __attribute__((__may_alias__));
typedef uint16_t arb_half __attribute__((__may_alias__));

typedef void (*arb_void_call)(void);
typedef uint64_t (*arb_clock_call)(void);
typedef uint32_t (*arb_hook_call)(uint32_t, uint8_t *, void *);
typedef uint32_t (*arb_conflict_call)(void *, void *);
typedef void (*arb_assert_call)(uint32_t, const char *, uint32_t);
typedef void (*arb_assert_value_call)(uint32_t, uint32_t,
                                      const char *, uint32_t);
typedef void (*arb_list_pair_call)(void *, void *);
typedef void (*arb_list_triple_call)(void *, void *, void *);
typedef void (*arb_element_call)(void *);

#define ARB_CLOCK_MASK UINT32_C(0x0fffffff)
#define ARB_CLOCK_HALF UINT32_C(0x08000000)
#define ARB_TICK       UINT32_C(625)

static inline uint32_t arb_get_word(const void *p, unsigned offset)
{
    return *(const arb_word *)((const unsigned char *)p + offset);
}

static inline unsigned arb_mode(const void *p)
{
    return *(const arb_half *)((const unsigned char *)p + 20) >> 14;
}

static inline unsigned arb_priority(const void *p)
{
    return ((const unsigned char *)p)[22];
}

static inline void *arb_get_link(const void *p, unsigned offset)
{
    return (void *)(uintptr_t)arb_get_word(p, offset);
}

static inline void arb_set_start(void *p, uint32_t start)
{
    *(volatile arb_word *)((unsigned char *)p + 4) = start;
}

static inline int arb_fits_before_limit(const void *p)
{
    uint32_t limit = arb_get_word(p, 12);
    uint32_t start = arb_get_word(p, 4);
    uint32_t forward = (limit - start) & ARB_CLOCK_MASK;
    int32_t remaining = forward <= ARB_CLOCK_HALF
        ? (int32_t)forward
        : -(int32_t)((start - limit) & ARB_CLOCK_MASK);

    return remaining >= (int32_t)(arb_get_word(p, 16) / ARB_TICK);
}

uint32_t r_sch_arb_insert(void *element)
{
    static const char source_file[] = "sch_arb.c";
    uint8_t result = 0;
    void *previous = 0;
    void *first_cancel = 0;
    void *last_cancel = 0;
    uint8_t cancel_count = 0;

    uint32_t duration = arb_get_word(element, 16);
    if (duration - ARB_TICK > UINT32_C(0x6180f)) {
        ((arb_assert_value_call)r_plf_funcs_p[12 / 4])(
            duration, 0, source_file, 662);
    }

    if (arb_get_word(element, 8) >= ARB_TICK) {
        ((arb_assert_call)r_plf_funcs_p[8 / 4])(0, source_file, 663);
    }

    if (((arb_hook_call)r_ip_funcs_p[2144 / 4])(1, &result, element))
        return result;

    ((arb_void_call)r_osi_funcs_p[20 / 4])();

    /* The clock entry returns the coarse and fine words in a0 and a1. */
    uint64_t clock = ((arb_clock_call)r_modules_funcs_p[708 / 4])();
    uint32_t earliest = ((uint32_t)clock + rwip_prog_delay[0]) & ARB_CLOCK_MASK;
    uint32_t fine = (uint32_t)(clock >> 32) + UINT32_C(1000);
    while (fine >= ARB_TICK) {
        earliest = (earliest + 1) & ARB_CLOCK_MASK;
        fine -= ARB_TICK;
    }

    uint32_t start = arb_get_word(element, 4);
    unsigned mode = arb_mode(element);
    if (((start - earliest) & ARB_CLOCK_MASK) > UINT32_C(0x07fffffe) ||
        (start == earliest && arb_get_word(element, 8) < fine)) {
        if (mode == 0)
            goto reject;

        uint32_t element_fine = arb_get_word(element, 8);
        arb_set_start(element, earliest);
        if (element_fine < fine)
            arb_set_start(element, (earliest + 1) & ARB_CLOCK_MASK);
    }

    if (mode > 1 && !arb_fits_before_limit(element))
        goto reject;

    void *current = arb_get_link(sch_arb_env, 8);
    if (current == 0)
        current = arb_get_link(sch_arb_env, 0);

    while (current != 0) {
        if (current == element) {
            ((arb_assert_call)r_plf_funcs_p[8 / 4])(0, source_file, 750);
        }

        uint32_t conflict =
            ((arb_conflict_call)r_ip_funcs_p[1696 / 4])(element, current);
        if (conflict == 0)
            break;

        if (conflict != 5) {
            unsigned incoming_priority = arb_priority(element);
            unsigned current_priority = arb_priority(current);

            if (current_priority < incoming_priority &&
                current != arb_get_link(sch_arb_env, 8)) {
                if (first_cancel == 0)
                    first_cancel = current;
                cancel_count = (uint8_t)(cancel_count + 1);
                last_cancel = current;
                if ((conflict & UINT32_C(253)) == 1)
                    break;
            } else if (arb_mode(element) != 0) {
                uint32_t end_fine = arb_get_word(current, 8) +
                                    arb_get_word(current, 16);
                uint32_t next_start = arb_get_word(current, 4) +
                                      end_fine / ARB_TICK;
                if (arb_get_word(element, 8) < end_fine % ARB_TICK)
                    ++next_start;
                arb_set_start(element, next_start & ARB_CLOCK_MASK);
                cancel_count = 0;
                last_cancel = 0;
                first_cancel = 0;
            } else {
                if (current_priority >= incoming_priority ||
                    current != arb_get_link(sch_arb_env, 8) ||
                    (uint8_t)(conflict - 3) > 1)
                    goto reject;
                if (conflict == 3)
                    break;
            }
        }

        if (arb_mode(element) > 1 && !arb_fits_before_limit(element))
            goto reject;

        if (current == arb_get_link(sch_arb_env, 8)) {
            current = arb_get_link(sch_arb_env, 0);
        } else {
            if (cancel_count == 0)
                previous = current;
            current = arb_get_link(current, 0);
        }
    }

    if (result != 1) {
        if (first_cancel != 0) {
            ((arb_list_triple_call)r_modules_funcs_p[36 / 4])(
                sch_arb_env, previous, last_cancel);
            ((arb_list_triple_call)r_modules_funcs_p[72 / 4])(
                sch_arb_env + 12, first_cancel, last_cancel);
        }

        if (previous != 0) {
            ((arb_list_triple_call)r_modules_funcs_p[48 / 4])(
                sch_arb_env, previous, element);
        } else {
            ((arb_list_pair_call)r_modules_funcs_p[76 / 4])(
                sch_arb_env, element);
            ((arb_void_call)r_ip_funcs_p[1716 / 4])();
        }

        if (first_cancel != 0)
            ((arb_element_call)r_ip_funcs_p[1700 / 4])(element);
    }
    goto finish;

reject:
    result = 1;

finish:
    ((arb_void_call)r_osi_funcs_p[24 / 4])();
    ((arb_hook_call)r_ip_funcs_p[2144 / 4])(0, &result, element);
    return result;
}
