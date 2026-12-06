/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t aa_gen[];
extern uint8_t LLM_AA_CT1[];
extern uint8_t LLM_AA_CT2[];
extern void **r_osi_funcs_p;

uint32_t r_lld_aa_gen(uint32_t dst_addr, uint32_t arg)
{
    uint32_t (*random_word)(void) =
        (uint32_t (*)(void))r_osi_funcs_p[34];
    uint32_t random = random_word();
    uint8_t *dst = (uint8_t *)(uintptr_t)dst_addr;
    uint32_t bit = 1u << (random & 3u);

    uint32_t upper = (uint32_t)LLM_AA_CT2[aa_gen[2]] << 4;
    dst[0] = (uint8_t)(upper | (aa_gen[0] & 15u) | bit);

    uint32_t counter = aa_gen[0];
    upper = (uint32_t)LLM_AA_CT2[aa_gen[2]] << 4;
    dst[1] = (uint8_t)(upper | (counter >> 4));

    upper = (uint32_t)LLM_AA_CT2[aa_gen[2]] << 4;
    aa_gen[0] = (uint8_t)(counter + 1u);
    uint32_t index = aa_gen[1];
    dst[2] = (uint8_t)(upper | (arg & 15u));

    upper = (uint32_t)LLM_AA_CT1[index] << 4;
    dst[3] = (uint8_t)(upper | ((random >> 4) & 15u) | bit);

    aa_gen[2] = (uint8_t)((aa_gen[2] + 1u) & 1u);
    aa_gen[1] = (uint8_t)((index + 1u) % 3u);

    return (uint32_t)(uintptr_t)aa_gen;
}
