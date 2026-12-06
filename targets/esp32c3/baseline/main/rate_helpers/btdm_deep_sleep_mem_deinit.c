/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lc_mem_addr[];
extern uint8_t bb_mem_addr[];
extern uint8_t bb_agc_mem_addr[];
extern void **r_osi_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) slot_word_t;

static uint32_t release_slot(uint8_t *slot)
{
    slot_word_t *word = (slot_word_t *)slot;
    register uint32_t result __asm__("a0") = *word;

    if (result != 0) {
        void *target = r_osi_funcs_p[31];

        /* Preserve the callback's raw a0 without assuming its C return type. */
        __asm__ volatile (
            "jalr ra, 0(%1)"
            : "+r"(result)
            : "r"(target)
            : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
              "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
        );

        *word = 0;
    }

    return result;
}

uint32_t btdm_deep_sleep_mem_deinit(void)
{
    release_slot(lc_mem_addr);
    release_slot(bb_mem_addr);
    return release_slot(bb_agc_mem_addr);
}
