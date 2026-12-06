/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t addr)
{
    return *(volatile uint8_t *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(volatile alias_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uintptr_t env_addr(void)
{
    return load32((uintptr_t)lld_init_env);
}

static inline uintptr_t table_entry(void ***table, uintptr_t offset)
{
    return load32((uintptr_t)load32((uintptr_t)table) + offset);
}

/* Capture the actual ABI return register, including for callbacks whose
   source-level return type is not known. */
#define CALL_CLOBBERS \
    "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6", \
    "a4", "a5", "a6", "a7", "memory"

static inline uint32_t call1(uintptr_t fn, uint32_t x0)
{
    register uint32_t a0 __asm__("a0") = x0;

    __asm__ volatile ("jalr ra, 0(%[fn])"
                      : "+r"(a0)
                      : [fn] "r"(fn)
                      : "a1", "a2", "a3", CALL_CLOBBERS);
    return a0;
}

static inline void call2(uintptr_t fn, uint32_t x0, uint32_t x1)
{
    register uint32_t a0 __asm__("a0") = x0;
    register uint32_t a1 __asm__("a1") = x1;

    __asm__ volatile ("jalr ra, 0(%[fn])"
                      : "+r"(a0), "+r"(a1)
                      : [fn] "r"(fn)
                      : "a2", "a3", CALL_CLOBBERS);
}

static inline uint32_t call4(uintptr_t fn, uint32_t x0, uint32_t x1,
                             uint32_t x2, uint32_t x3)
{
    register uint32_t a0 __asm__("a0") = x0;
    register uint32_t a1 __asm__("a1") = x1;
    register uint32_t a2 __asm__("a2") = x2;
    register uint32_t a3 __asm__("a3") = x3;

    __asm__ volatile ("jalr ra, 0(%[fn])"
                      : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3)
                      : [fn] "r"(fn)
                      : CALL_CLOBBERS);
    return a0;
}

#undef CALL_CLOBBERS

uint32_t r_lld_init_end(void);

/* The machine-level entry preserves incoming a0 on paths with no calls.
   Bind a C parameter to that register without changing the public prototype. */
uint32_t lld_init_end_entry(uint32_t incoming_a0) __asm__("r_lld_init_end");

uint32_t lld_init_end_entry(uint32_t incoming_a0)
{
    uint32_t result = incoming_a0;

    for (unsigned i = 0; i < 2; ++i) {
        uintptr_t offset = 4u * i;
        uintptr_t context = load32(env_addr() + offset);

        if (context == 0)
            continue;

        uint8_t state = load8(context + 49);
        if (state == 0) {
            call2(table_entry(&r_ip_funcs_p, 1720), context, 0);
            (void)call1(table_entry(&r_ip_funcs_p, 1816), 1);

            uintptr_t env = env_addr();
            uintptr_t release = table_entry(&r_modules_funcs_p, 272);
            result = call1(release, load32(env + offset));

            env = env_addr();
            store32(env + offset, 0);
            store8(env + 43, (uint8_t)(load8(env + 43) & ~(1u << i)));
        } else if (state == 1) {
            uint32_t index = load8(context + 82);
            result = call1(table_entry(&r_plf_funcs_p, 188), 1024);
            store16((uintptr_t)result + 90u * index + 32u, state);

            uintptr_t reg = UINT32_C(0x60031000);
            uint32_t value = load32(reg);
            store32(reg, (value & UINT32_C(0xfeffffff)) |
                         UINT32_C(0x01000000));
            store8(context + 49, 2);
        }
    }

    uintptr_t env = env_addr();
    if (load8(env + 43) == 0) {
        uintptr_t message = load32(env + 8);
        if (message == 0) {
            message = call4(table_entry(&r_modules_funcs_p, 200),
                            521, 0, 255, 56);
            uint8_t value = load8(env_addr() + 44);
            store8(message + 1, 0);
            store8(message, value);
        }

        (void)call1(table_entry(&r_modules_funcs_p, 224), message);
        uintptr_t release = table_entry(&r_modules_funcs_p, 272);
        result = call1(release, env_addr());
        store32((uintptr_t)lld_init_env, 0);
    }

    return result;
}
