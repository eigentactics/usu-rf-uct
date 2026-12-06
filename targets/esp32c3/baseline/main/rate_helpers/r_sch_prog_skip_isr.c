/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*assert_hook_t)(uint32_t, const char *, uint32_t);
typedef uint32_t (*descriptor_hook_t)(uint32_t);
typedef uint32_t (*skip_callback_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*module_hook_t)(uint32_t);

uint32_t r_sch_prog_skip_isr(void)
{
    uint32_t a0;

    /* Some exit paths return the live a0 without assigning it. */
    __asm__ volatile ("mv %0, a0" : "=r"(a0) : : "memory");

    volatile uint8_t *const env = sch_prog_env;

    if (env[258] == 0)
        a0 = ((assert_hook_t)r_plf_funcs_p[2])(0, "sch_prog.c", 506);

    uint32_t index = env[256];

    for (;;) {
        const uint32_t count = env[258];

        if (count == 0)
            return ((module_hook_t)r_modules_funcs_p[172])(512);

        if (env[257] == index) {
            if (count == 1)
                env[257] = (uint8_t)((env[256] + 1u) & 15u);
            return a0;
        }

        const uint32_t offset = index << 4;
        const uint32_t next = (index + 1u) & 15u;
        volatile uint8_t *const entry = env + offset;

        if (entry[12] != 0) {
            a0 = ((descriptor_hook_t)r_plf_funcs_p[47])(0) + offset;
            const uint32_t descriptor =
                *(const volatile alias_u16 *)(uintptr_t)a0;

            if (((descriptor >> 3) & 7u) == 6u) {
                const uint32_t callback =
                    *(const volatile alias_u32 *)(entry + 4);

                if (callback != 0) {
                    const uint32_t arg1 =
                        *(const volatile alias_u32 *)(entry + 8);
                    const uint32_t arg0 =
                        *(const volatile alias_u32 *)(entry + 0);
                    a0 = ((skip_callback_t)(uintptr_t)callback)(arg0, arg1, 4);
                } else {
                    a0 = ((assert_hook_t)r_plf_funcs_p[2])(0, "sch_prog.c", 527);
                }

                if (env[256] == index)
                    env[256] = (uint8_t)next;

                const uint32_t remaining = env[258];
                entry[12] = 0;
                env[258] = (uint8_t)(remaining - 1u);
            }
        }

        index = next;
    }
}
