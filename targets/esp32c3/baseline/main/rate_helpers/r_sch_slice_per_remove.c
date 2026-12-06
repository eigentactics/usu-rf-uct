/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t slice_word_t __attribute__((__may_alias__));
typedef void (*slice_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*slice_compute_fn)(void);

uint32_t r_sch_slice_per_remove(uint32_t type, uint32_t index)
{
    if (type - UINT32_C(3) <= UINT32_C(1)) {
        uint32_t offset = (index << 3) + UINT32_C(12);
        volatile slice_word_t *entry =
            (volatile slice_word_t *)(sch_slice_env + offset);
        volatile slice_word_t *mask =
            (volatile slice_word_t *)(sch_slice_env + 8);

        *entry = 0;
        *mask = *mask & ~(UINT32_C(1) << (index & UINT32_C(31)));
    } else {
        slice_assert_fn report = (slice_assert_fn)r_plf_funcs_p[8 / 4];
        report(0, "sch_slice.c", 584);
    }

    slice_compute_fn compute = (slice_compute_fn)r_ip_funcs_p[1820 / 4];
    return compute();
}
