/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ecc_env[];
extern void **r_modules_funcs_p;

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t halfword_alias __attribute__((__may_alias__));

typedef void (*unlink_fn)(void *, void *, void *);

static inline uint32_t load_word(const void *p)
{
    return *(const word_alias *)p;
}

static inline uint16_t load_halfword(const void *p)
{
    return *(const halfword_alias *)p;
}

/* Capture the RV32 a0 value even if the callee has a void C return type. */
static inline uint32_t call_and_read_a0(void *entry, uint32_t arg)
{
    register uint32_t a0 __asm__("a0") = arg;

    __asm__ volatile (
        "jalr ra, 0(%1)"
        : "+r"(a0)
        : "r"(entry)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return a0;
}

uint32_t r_ecc_abort_key256_generation(uint32_t key_id)
{
    uint8_t *prev = 0;
    uint8_t *node = (uint8_t *)(uintptr_t)load_word(ecc_env);

    while (node != 0) {
        if (load_halfword(node + 318) == key_id) {
            ((unlink_fn)r_modules_funcs_p[8])(ecc_env, prev, node);

            uint32_t payload = load_word(node + 328);
            if (payload != 0)
                (void)call_and_read_a0(r_modules_funcs_p[68], payload);

            uint32_t result = call_and_read_a0(
                r_modules_funcs_p[68], (uint32_t)(uintptr_t)node);

            if (load_word(ecc_env) != 0)
                return result;

            return call_and_read_a0(r_modules_funcs_p[59], 1);
        }

        prev = node;
        node = (uint8_t *)(uintptr_t)load_word(node);
    }

    return key_id;
}
