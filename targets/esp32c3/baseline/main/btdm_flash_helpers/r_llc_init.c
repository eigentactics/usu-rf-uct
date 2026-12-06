/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t llc_halfword __attribute__((__may_alias__));
typedef uint32_t llc_word __attribute__((__may_alias__));

extern unsigned char llc_env[];
extern const unsigned char TASK_DESC_LLC_FLASH[];

/* These declarations describe the RV32 call interface. In particular,
   uintptr_t captures the full a0 value left by an external call. */
extern uintptr_t r_llc_enc_state_get(void);
extern uintptr_t r_ke_task_create(uint32_t task, const void *desc);
extern const unsigned char *r_sdk_config_get_opts(void);
extern uintptr_t r_llc_cleanup(uint32_t index, uint32_t reset);

/* Use a non-builtin C name so the external memset call is retained. */
extern void *llc_call_memset(void *, int, size_t) __asm__("memset");

uintptr_t r_llc_init(uint32_t mode)
{
    uintptr_t state = r_llc_enc_state_get();

    switch (mode) {
    case 0:
        return r_ke_task_create(1, TASK_DESC_LLC_FLASH);

    case 1: {
        uintptr_t result = (uintptr_t)llc_call_memset(llc_env, 0, 40);
        volatile llc_halfword *halfwords = (volatile llc_halfword *)state;
        halfwords[0] = 0;
        halfwords[1] = 0;
        return result;
    }

    case 2: {
        volatile llc_halfword *halfwords = (volatile llc_halfword *)state;
        halfwords[0] = 0;
        halfwords[1] = 0;

        const unsigned char *opts = r_sdk_config_get_opts();
        uintptr_t result = (uintptr_t)opts;
        unsigned index = ((unsigned)((const volatile unsigned char *)opts)[13]
                          - 1u) & 0xffu;

        /* The original loop runs while the low byte is nonnegative
           when interpreted as a signed byte. */
        while (index < 0x80u) {
            llc_word entry =
                *(const volatile llc_word *)(llc_env + 4u * index);
            result = index;
            if (entry != 0)
                result = r_llc_cleanup(index, 1);
            index = (index - 1u) & 0xffu;
        }

        return result;
    }

    default:
        return state;
    }
}
