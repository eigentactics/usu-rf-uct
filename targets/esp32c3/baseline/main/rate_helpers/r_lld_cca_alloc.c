/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_lld_env;
extern void **r_osi_funcs_p;

typedef void *(*osi_alloc_fn)(size_t);
typedef uint32_t __attribute__((__may_alias__)) lld_word_t;

uint32_t r_lld_cca_alloc(void)
{
    static const unsigned offsets[] = {264, 268, 272, 280, 276};
    static const size_t sizes[] = {40, 40, 40, 5, 40};
    void **table = *(void **volatile *)&r_osi_funcs_p;
    uint32_t result;

    for (unsigned i = 0; i < sizeof offsets / sizeof offsets[0]; ++i) {
        osi_alloc_fn alloc = (osi_alloc_fn)((void *volatile *)table)[30];
        unsigned char *env = *(void *volatile *)&p_lld_env;

        result = (uint32_t)(uintptr_t)alloc(sizes[i]);

        if (i + 1 < sizeof offsets / sizeof offsets[0])
            table = *(void **volatile *)&r_osi_funcs_p;

        *(volatile lld_word_t *)(env + offsets[i]) = result;
    }

    return result;
}
