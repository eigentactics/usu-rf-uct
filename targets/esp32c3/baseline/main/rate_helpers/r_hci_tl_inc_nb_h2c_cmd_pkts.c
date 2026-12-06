/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];

/* The original leaves the incoming value of a0 unchanged. */
__attribute__((naked))
uint32_t r_hci_tl_inc_nb_h2c_cmd_pkts(void)
{
    __asm__(
        "lui a5, %hi(hci_tl_env)\n\t"
        "addi a5, a5, %lo(hci_tl_env)\n\t"
        "lb a4, 21(a5)\n\t"
        "li a3, 4\n\t"
        "blt a3, a4, 1f\n\t"
        "addi a4, a4, 1\n\t"
        "sb a4, 21(a5)\n\t"
        "1: ret"
    );
}
