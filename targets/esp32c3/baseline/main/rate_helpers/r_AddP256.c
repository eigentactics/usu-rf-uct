/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern uint8_t bigHexP256[];

uint32_t r_AddP256(void *value)
{
    typedef void (*add_fn)(void *, void *, void *);
    struct {
        unsigned char data[36];
        uint32_t word36;
        uint32_t word40;
        unsigned char scratch[8];
    } sum;

    add_fn add = (add_fn)r_modules_funcs_p[940 / 4];
    add(bigHexP256, value, &sum);

    /* Preserve the external memcpy call and its actual return value. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    void *result = copy(value, &sum, 34);

    uint32_t word36 = sum.word36;
    unsigned char *dst = value;
    *(volatile uint32_t *)(dst + 40) = 0;
    *(volatile uint32_t *)(dst + 36) = word36;

    return (uint32_t)(uintptr_t)result;
}
