/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t coef_B[];

/* Alternate C names keep these calls from being folded as builtins. */
extern void *ecc_memset(void *, int, size_t) __asm__("memset");
extern int ecc_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef struct {
    uint8_t bytes[34];
    uint8_t padding[2];
    uint32_t tail[2];
} ecc_work_t;

typedef void (*ecc_module_op_t)(uint32_t, uint32_t, uint32_t);

static inline uint32_t ecc_addr(const void *p)
{
    return (uint32_t)(uintptr_t)p;
}

static inline void ecc_module_call(size_t slot, uint32_t a0,
                                   uint32_t a1, uint32_t a2)
{
    ecc_module_op_t op = (ecc_module_op_t)(uintptr_t)r_modules_funcs_p[slot];
    op(a0, a1, a2);
}

uint32_t r_ecc_is_valid_point(uint32_t x, uint32_t y)
{
    ecc_work_t work[7];

    for (size_t i = 0; i < 7; ++i) {
        ecc_memset(&work[i], 0, 34);
        work[i].tail[0] = 0;
        work[i].tail[1] = 0;
    }

    ecc_module_call(924 / 4, y, y, ecc_addr(&work[0]));
    ecc_module_call(924 / 4, x, x, ecc_addr(&work[1]));
    ecc_module_call(924 / 4, x, ecc_addr(&work[1]), ecc_addr(&work[2]));
    ecc_module_call(852 / 4, x, x, ecc_addr(&work[3]));
    ecc_module_call(852 / 4, ecc_addr(&work[3]), x, ecc_addr(&work[4]));
    ecc_module_call(944 / 4, ecc_addr(&work[2]), ecc_addr(&work[4]),
                    ecc_addr(&work[5]));
    ecc_module_call(852 / 4, ecc_addr(&work[5]), ecc_addr(coef_B),
                    ecc_addr(&work[6]));

    return (uint32_t)(ecc_memcmp(&work[0], &work[6], 34) == 0);
}
