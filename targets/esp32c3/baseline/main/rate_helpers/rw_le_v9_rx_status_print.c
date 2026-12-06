/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_rx_phyinfo(uint32_t, uint32_t,
                               void *, void *, void *, void *);
extern int phy_printf(const char *, ...);

uint32_t rw_le_v9_rx_status_print(uint32_t);

/* The original forwards the incoming a1 register unchanged to phyinfo,
   although a1 is not part of the public C prototype. */
uint32_t rx_status_print_entry(uint32_t addr, uint32_t incoming_a1)
    __asm__("rw_le_v9_rx_status_print");

uint32_t rx_status_print_entry(uint32_t addr, uint32_t incoming_a1)
{
    const volatile uint32_t *status_words =
        (const volatile uint32_t *)(uintptr_t)addr;
    uint32_t status = status_words[0];
    uint32_t info = status_words[1];
    uint32_t status_again = status_words[0];

    if ((status_again & 0x8000u) == 0 || (status & 0x10000u) != 0)
        return addr;

    uint32_t output[4];
    rw_le_v9_rx_phyinfo(addr, incoming_a1,
                       &output[0], &output[1], &output[2], &output[3]);

    const signed char *bytes = (const signed char *)output;
    int signal = (int)((info >> 16) & 0xffu);
    if (signal >= 128)
        signal -= 256;

    return (uint32_t)phy_printf("%3x %d %d %d\n",
                                (unsigned int)((status >> 16) & 0x3ffu),
                                signal, (int)bytes[4], (int)bytes[12]);
}
