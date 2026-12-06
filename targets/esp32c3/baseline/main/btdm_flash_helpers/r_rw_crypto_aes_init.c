/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t aes_env[];

/* Capture the value left in RV32 register a0 by the ROM call. */
extern uintptr_t r_co_list_init(void *list);
extern void *r_co_list_pop_front(void *list);
extern void r_ke_free(void *element);

uintptr_t r_rw_crypto_aes_init(uintptr_t phase)
{
    if (phase == 2u) {
        while (*(volatile uint32_t *)&aes_env[0] != 0u) {
            void *element = r_co_list_pop_front(aes_env);
            r_ke_free(element);
        }
    } else if (phase != 1u) {
        return phase;
    }

    uintptr_t result = r_co_list_init(aes_env);
    ((volatile unsigned char *)aes_env)[8] = 0;
    return result;
}
