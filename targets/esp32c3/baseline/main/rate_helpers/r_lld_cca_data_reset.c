/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_lld_env;

/* Use a non-builtin C name to retain the external memset calls. */
extern void *cca_memset(void *, int, size_t) __asm__("memset");

typedef void *cca_pointer_word __attribute__((__may_alias__));
typedef uint16_t cca_halfword __attribute__((__may_alias__));

static inline unsigned char *cca_env(void)
{
    return *(void *volatile *)&p_lld_env;
}

static inline void *cca_buffer(size_t offset)
{
    return *(const volatile cca_pointer_word *)(cca_env() + offset);
}

uint32_t r_lld_cca_data_reset(void)
{
    cca_memset(cca_buffer(264), 0, 40);
    cca_memset(cca_buffer(268), 0, 40);
    cca_memset(cca_buffer(272), 0, 40);

    volatile unsigned char *flags = cca_buffer(280);
    flags[0] = 0;
    flags[1] = 0;
    flags[2] = 0;
    flags[3] = 0;
    flags[4] = 0;

    void *result = cca_memset(cca_buffer(276), 0, 40);
    *(volatile cca_halfword *)(cca_env() + 260) = UINT16_C(0xff00);

    return (uint32_t)(uintptr_t)result;
}
