/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern uint8_t rwip_rf[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

#define TABLE_BASE(symbol) (*(void **volatile *)&(symbol))
#define TABLE_ENTRY(base, offset) \
    (((void *volatile *)(base))[(offset) / 4u])

uint32_t r_lld_test_stop_hack(void)
{
    uint32_t result = 12;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031000u;

    ((void (*)(void))TABLE_ENTRY(TABLE_BASE(r_osi_funcs_p), 20))();

    volatile uint8_t *env =
        (volatile uint8_t *)(uintptr_t)*(const volatile alias_u32 *)lld_test_env;

    if (env != 0) {
        ((void (*)(uint32_t))(uintptr_t)
            *(const volatile alias_u32 *)(rwip_rf + 4))(1);

        *control = *control & UINT32_C(0xffffbfff);

        uint8_t state = env[42];
        if (state == 0) {
            ((void (*)(void *, uint32_t))
                TABLE_ENTRY(TABLE_BASE(r_ip_funcs_p), 1720))((void *)env, 0);

            void **modules = TABLE_BASE(r_modules_funcs_p);
            *(volatile uint32_t *)(uintptr_t)0x600310d0u = 0;

            void *message =
                ((void *(*)(uint16_t, uint16_t, uint16_t, uint16_t))
                    TABLE_ENTRY(modules, 200))(522, 0, 255, 4);

            ((volatile uint8_t *)message)[0] = 0;

            uint16_t count = 0;
            if (env[38] == 0) {
                const uint8_t *base = ((const uint8_t *(*)(uint32_t))
                    TABLE_ENTRY(TABLE_BASE(r_plf_funcs_p), 188))(1024);
                count = *(const volatile alias_u16 *)(base + 74);
            }
            *(volatile alias_u16 *)((uint8_t *)message + 2) = count;

            ((void (*)(void *))
                TABLE_ENTRY(TABLE_BASE(r_modules_funcs_p), 224))(message);
            ((void (*)(uint32_t))
                TABLE_ENTRY(TABLE_BASE(r_ip_funcs_p), 500))(0);
        } else if (state == 1) {
            *control = *control | UINT32_C(0x04000000);
            env[42] = 2;
        }
        result = 0;
    }

    ((void (*)(void))TABLE_ENTRY(TABLE_BASE(r_osi_funcs_p), 24))();
    return result;
}
