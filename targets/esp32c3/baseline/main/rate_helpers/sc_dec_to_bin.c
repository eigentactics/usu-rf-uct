/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *SC_TAG;

static const char log_format[] = "I (%d) %s: %d\n";

static uint32_t call_timestamp(void *fn, uint32_t previous, void *tag)
{
    register uint32_t a0 __asm__("a0") = previous;
    register void *a1 __asm__("a1") = tag;
    register void *a5 __asm__("a5") = fn;

    __asm__ volatile (
        "jalr ra, 0(%[fn])"
        : "+r"(a0), "+r"(a1), [fn] "+r"(a5)
        :
        : "ra", "a2", "a3", "a4", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}

static uint32_t call_log(void *fn, void *old_tag, uint32_t timestamp,
                         void *new_tag, uint32_t bit)
{
    register uint32_t a0 __asm__("a0") = 3;
    register void *a1 __asm__("a1") = old_tag;
    register const char *a2 __asm__("a2") = log_format;
    register uint32_t a3 __asm__("a3") = timestamp;
    register void *a4 __asm__("a4") = new_tag;
    register uint32_t a5 __asm__("a5") = bit;
    register void *a6 __asm__("a6") = fn;

    /* The original tail call leaves the logger's raw a0 as the result. */
    __asm__ volatile (
        "jalr ra, 0(%[fn])"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3),
          "+r"(a4), "+r"(a5), [fn] "+r"(a6)
        :
        : "ra", "a7", "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}

static uint32_t emit_bits(uint32_t value)
{
    if (value == 0)
        return 0;

    uint32_t result = emit_bits(value >> 1);
    void **ops = g_osi_funcs_p;
    if (ops == 0)
        return result;

    void *logger = ops[332 / sizeof(void *)];
    if (logger == 0)
        return result;

    void *old_tag = SC_TAG;
    uint32_t timestamp = call_timestamp(ops[340 / sizeof(void *)],
                                        result, old_tag);
    return call_log(logger, old_tag, timestamp, SC_TAG, value & 1u);
}

uint32_t sc_dec_to_bin(uint32_t value)
{
    return emit_bits(value);
}
