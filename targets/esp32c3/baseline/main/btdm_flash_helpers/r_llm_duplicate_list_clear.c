/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Bind this reference to the original llm.o anchor at link time.
   If the anchor is local, it must be exposed under this name. */
extern unsigned char *llm_state_anchor __asm__("w59_llm_LANCHOR0");

extern void llm_util_flush_list(void *list);
extern uintptr_t r_ble_log_internal_x0(uintptr_t arg);

typedef uint32_t llm_word_t __attribute__((__may_alias__));

uintptr_t r_llm_duplicate_list_clear(void)
{
    unsigned char *const state = llm_state_anchor;

    llm_util_flush_list(state + 16);
    llm_util_flush_list(state);

    *(volatile llm_word_t *)(state + 24) = 0;
    *(volatile llm_word_t *)(state + 28) = 0;

    return r_ble_log_internal_x0((uintptr_t)0x40c1016dU);
}
