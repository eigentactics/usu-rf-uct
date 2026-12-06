/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern uint32_t r_llm_adv_set_release(uint32_t);

uint32_t r_llm_adv_set_release_hack(uint32_t index)
{
    const unsigned char *field = (const unsigned char *)p_llm_env + 8;
    uint32_t base = (uint32_t)field[0]
                  | ((uint32_t)field[1] << 8)
                  | ((uint32_t)field[2] << 16)
                  | ((uint32_t)field[3] << 24);
    uint32_t address = base + index * UINT32_C(68) + UINT32_C(4);

    /* Preserve the external call rather than inlining the six-byte clear. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear((void *)(uintptr_t)address, 0, 6);

    return r_llm_adv_set_release(index);
}
