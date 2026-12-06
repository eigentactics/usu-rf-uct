/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t list_word_t __attribute__((__may_alias__));
typedef uint32_t (*list_assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_co_list_merge(void *dst, void *src)
{
    volatile list_word_t *const dst_words = dst;
    volatile list_word_t *const src_words = src;
    uint32_t result = (uint32_t)(uintptr_t)dst;

    if (src_words[0] == 0) {
        list_assert_fn report = (list_assert_fn)r_plf_funcs_p[2];
        /* Preserve the callback's a0 value if it returns. */
        result = report(0, "co_list.c", 353);
    }

    const uint32_t dst_head = dst_words[0];
    const uint32_t src_head = src_words[0];
    const uint32_t src_tail = src_words[1];

    if (dst_head == 0) {
        dst_words[0] = src_head;
    } else {
        volatile list_word_t *const dst_tail =
            (volatile list_word_t *)(uintptr_t)dst_words[1];
        dst_tail[0] = src_head;
    }

    dst_words[1] = src_tail;
    src_words[0] = 0;
    return result;
}
