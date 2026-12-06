/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ets_delay_us(uint32_t us);
extern int phy_printf(const char *format, ...);

uint32_t dactrig(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60033d64u;
    volatile uint32_t *const clear_reg =
        (volatile uint32_t *)(uintptr_t)0x60033d5cu;

    *control = *control & 0x7fffffffu;

    for (uint32_t i = 0; i < 0x10000u; ++i) {
        const uintptr_t address = (uintptr_t)0x3fcb0000u + i;
        const uint32_t value = (i >> 3) + 0x100u;

        /* The original issues a word store at every byte offset. */
        __asm__ volatile ("sw %0, 0(%1)"
                          :
                          : "r"(value), "r"(address)
                          : "memory");
    }

    *control = (*control & 0xffffc000u) | (arg0 & 0x3fffu);

    if (arg1 == 1u)
        *control = *control & 0xffff7fffu;
    else
        *control = *control | 0x00008000u;

    if (arg2 == 0u)
        *control = *control & 0xfff7ffffu;
    else
        *control = *control | 0x00080000u;

    *control = (*control & 0xf00fffffu) | ((arg0 << 20) & 0x0ff00000u);
    *control = *control | 0x80000000u;

    while ((*control & 0x00040000u) == 0u) {
    }

    ets_delay_us(10000u);
    *clear_reg = 0u;

    return (uint32_t)phy_printf("0x%x,0x%x,0x%x,0x%x\n",
                                (unsigned int)arg0, (unsigned int)arg1,
                                (unsigned int)arg2, (unsigned int)arg3);
}
