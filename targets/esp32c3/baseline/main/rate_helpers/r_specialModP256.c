/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t bigHexP256[];
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*module_u16_ptr_fn)(uint32_t, void *);
typedef uint32_t (*module_ptr_ptr_fn)(void *, void *);
typedef uint32_t (*module_ptr_fn)(void *);

static inline uint32_t load_word(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline uint16_t load_digit(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline void store_word(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static int at_least_p256(const uint8_t *value)
{
    uint32_t count = load_word(value + 36);
    uint32_t p_count = load_word(bigHexP256 + 36);

    if (count != p_count)
        return count > p_count;

    for (uint32_t i = 17u - count; i <= 16u; ++i) {
        uint16_t p_digit = load_digit(bigHexP256 + 2u * i);
        uint16_t digit = load_digit(value + 2u * i);

        if (digit != p_digit)
            return digit > p_digit;
    }

    return 1;
}

static uint32_t special_mod_p256_body(void *, uint8_t *)
    __asm__("special_mod_p256_body")
    __attribute__((__used__, __noinline__));

static uint32_t special_mod_p256_body(void *arg, uint8_t *scratch)
{
    uint8_t *value = arg;
    void *(*volatile zero_bytes)(void *, int, size_t) = memset;
    uint32_t result = (uint32_t)(uintptr_t)zero_bytes(scratch, 0, 34);
    uint32_t sign = load_word(value + 40);

    store_word(scratch + 36, 0);
    store_word(scratch + 40, 0);

    if (sign == 0) {
        if (!at_least_p256(value))
            return result;
    } else if (sign != 1) {
        return result;
    }

    uint32_t count = load_word(value + 36);
    if (count > load_word(bigHexP256 + 36)) {
        void **modules = r_modules_funcs_p;
        uint16_t digit = load_digit(value + 2u * (17u - count));
        (void)((module_u16_ptr_fn)modules[928 / 4])(digit, scratch);

        sign = load_word(value + 40);
        modules = r_modules_funcs_p;
        if (sign != 0)
            store_word(value + 40, 0);

        result = ((module_ptr_ptr_fn)modules[956 / 4])(value, scratch);

        if (sign != 0)
            store_word(value + 40, 1);
    }

    sign = load_word(value + 40);
    if (sign == 0) {
        if (at_least_p256(value))
            return ((module_ptr_ptr_fn)r_modules_funcs_p[952 / 4])(
                value, bigHexP256);
    } else if (sign == 1) {
        return ((module_ptr_fn)r_modules_funcs_p[856 / 4])(value);
    }

    return result;
}

/* Early exits can return memset's destination in a0. Keep that destination
   at the original offset from the entry stack pointer. */
__attribute__((__naked__))
uint32_t r_specialModP256(void *arg __attribute__((__unused__)))
{
    __asm__(
        "addi sp, sp, -80\n"
        "sw ra, 76(sp)\n"
        "addi a1, sp, 4\n"
        "call special_mod_p256_body\n"
        "lw ra, 76(sp)\n"
        "addi sp, sp, 80\n"
        "ret\n"
    );
}
