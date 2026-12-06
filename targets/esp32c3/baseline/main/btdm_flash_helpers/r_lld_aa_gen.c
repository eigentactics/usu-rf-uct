/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint32_t (*osi_random_fn)(void);

struct osi_aa_table {
    uint8_t reserved[136];
    osi_random_fn random;
};

extern const struct osi_aa_table *r_osi_funcs_p;
extern volatile uint8_t aa_gen[];
extern const volatile uint8_t LLM_AA_CT1[];
extern const volatile uint8_t LLM_AA_CT2[];

_Static_assert(sizeof(osi_random_fn) == 4, "Requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct osi_aa_table, random) == 136,
               "Incorrect OSI callback offset");

uint8_t *r_lld_aa_gen(uint8_t *dst, uint32_t arg)
{
    osi_random_fn random = r_osi_funcs_p->random;
    volatile uint8_t *out = dst;
    register uintptr_t a0 __asm__("a0") = (uintptr_t)dst;
    register uint32_t a1 __asm__("a1") = arg;

    /* Preserve the incoming a0 and a1 at the indirect call. */
    __asm__ volatile ("jalr ra, 0(%2)"
                      : "+r"(a0), "+r"(a1)
                      : "r"(random)
                      : "ra", "a2", "a3", "a4", "a5", "a6", "a7",
                        "t0", "t1", "t2", "t3", "t4", "t5", "t6",
                        "memory");

    uint32_t rnd = (uint32_t)a0;
    uint32_t bit = 1u << (rnd & 3u);

    uint32_t ct2 = LLM_AA_CT2[aa_gen[2]];
    uint32_t count = aa_gen[0];
    out[0] = (uint8_t)((ct2 << 4) | (count & 15u) | bit);

    uint32_t index2 = aa_gen[2];
    count = aa_gen[0];
    ct2 = LLM_AA_CT2[index2];
    out[1] = (uint8_t)((ct2 << 4) | (count >> 4));

    ct2 = LLM_AA_CT2[aa_gen[2]];
    aa_gen[0] = (uint8_t)(count + 1u);
    uint32_t index1 = aa_gen[1];
    out[2] = (uint8_t)((ct2 << 4) | (arg & 15u));

    uint32_t ct1 = LLM_AA_CT1[index1];
    out[3] = (uint8_t)((ct1 << 4) | ((rnd & 255u) >> 4) | bit);

    index2 = aa_gen[2];
    aa_gen[2] = (uint8_t)((index2 + 1u) & 1u);
    aa_gen[1] = (uint8_t)((index1 + 1u) % 3u);

    /* The retail body is void: a0 is left holding the %hi part of &aa_gen
     * from its address materialisation, not &aa_gen itself. */
    uintptr_t hi;
    __asm__("lui %0, %%hi(aa_gen)" : "=r"(hi));
    return (uint8_t *)hi;
}
