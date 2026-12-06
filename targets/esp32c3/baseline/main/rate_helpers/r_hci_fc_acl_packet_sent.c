/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_fc_env[];

/* The original leaves a0 unchanged, so preserve it as the return value. */
__attribute__((naked))
uint32_t r_hci_fc_acl_packet_sent(void)
{
    __asm__(
        "lui a5, %hi(hci_fc_env)\n\t"
        "addi a5, a5, %lo(hci_fc_env)\n\t"
        "lbu a4, 0(a5)\n\t"
        "beqz a4, 1f\n\t"
        "lhu a4, 6(a5)\n\t"
        "addi a4, a4, 1\n\t"
        "sh a4, 6(a5)\n"
        "1:\n\t"
        "ret\n\t"
    );
}
