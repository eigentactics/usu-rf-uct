/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_osi_funcs_p;

typedef uint32_t cca_word_t __attribute__((__may_alias__));

static uint32_t cca_release_slot(unsigned int offset)
{
    unsigned char *env = *(void *volatile *)&p_lld_env;
    register uint32_t arg_and_result __asm__("a0") =
        *(volatile cca_word_t *)(env + offset);

    if (arg_and_result == 0)
        return 0;

    void *target = r_osi_funcs_p[31];

    /* Preserve the raw a0 left by the callback, regardless of its C type. */
    __asm__ volatile (
        "jalr ra, 0(%[target])"
        : "+r" (arg_and_result)
        : [target] "r" (target)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    env = *(void *volatile *)&p_lld_env;
    *(volatile cca_word_t *)(env + offset) = 0;
    return arg_and_result;
}

uint32_t r_lld_cca_free(void)
{
    cca_release_slot(264);
    cca_release_slot(268);
    cca_release_slot(272);
    cca_release_slot(280);
    return cca_release_slot(276);
}
