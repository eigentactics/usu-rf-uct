/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The link must resolve this name to llm.o's original anchor storage. */
extern unsigned char *llm_anchor __asm__("w59_llm_LANCHOR0");

/* RV32 ABI view: capture the value left in a0 by the helper. */
extern uintptr_t r_co_list_init(void *list);

uintptr_t llm_exception_list_init(void)
{
    unsigned char *const base = llm_anchor;

    (void)r_co_list_init(base + 44);
    return r_co_list_init(base + 52);
}
