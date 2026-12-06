/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

static uint32_t rw_cca_fifo_print_impl(uint32_t incoming_a0)
    __asm__("rw_cca_fifo_print_impl") __attribute__((used, noinline));

static uint32_t rw_cca_fifo_print_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x600110d4u;
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)0x60011088u;
    volatile uint32_t *const trigger =
        (volatile uint32_t *)(uintptr_t)0x60011090u;
    volatile uint32_t *const fifo =
        (volatile uint32_t *)(uintptr_t)0x600110d8u;

    *control = *control & 0xfe1fffffu;
    if ((*status & 0x00080000u) == 0)
        return incoming_a0;

    *trigger = *trigger | 0x00080000u;

    uint32_t sample = *fifo;
    int middle = (int)((sample >> 15) & 0xffu);
    if (middle >= 128)
        middle -= 256;

    return (uint32_t)phy_printf("%d\t%d\t%d\n",
                               (int)(sample >> 30),
                               middle,
                               (int)((sample >> 23) & 0x7fu));
}

/* The no-print path returns with the incoming a0 unchanged. Forward it
   as an argument before any compiler-generated code can overwrite it. */
__attribute__((naked))
uint32_t rw_cca_fifo_print(void)
{
    __asm__("tail rw_cca_fifo_print_impl");
}
