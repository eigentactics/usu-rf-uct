/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_ip_funcs_p;

uint32_t r_hci_tl_c2h_data_flow_on(void);

/* Preserve the incoming a0 on the no-call path and leave all argument
 * registers untouched when tail-calling the table entry. */
__asm__(
    ".pushsection .text.r_hci_tl_c2h_data_flow_on,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl r_hci_tl_c2h_data_flow_on\n"
    ".type r_hci_tl_c2h_data_flow_on, @function\n"
    "r_hci_tl_c2h_data_flow_on:\n"
    "    lui a5, %hi(hci_tl_env + 22)\n"
    "    lbu a5, %lo(hci_tl_env + 22)(a5)\n"
    "    beqz a5, 1f\n"
    "    lui a5, %hi(r_ip_funcs_p)\n"
    "    lw a5, %lo(r_ip_funcs_p)(a5)\n"
    "    lw a5, 108(a5)\n"
    "    jr a5\n"
    "1:\n"
    "    ret\n"
    ".size r_hci_tl_c2h_data_flow_on, .-r_hci_tl_c2h_data_flow_on\n"
    ".popsection\n"
);
