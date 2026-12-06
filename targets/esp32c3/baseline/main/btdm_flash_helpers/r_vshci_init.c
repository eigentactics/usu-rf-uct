/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.r_vshci_init,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl r_vshci_init\n"
    ".type r_vshci_init, @function\n"
    "r_vshci_init:\n"
    "    bnez a0, 1f\n"
    "    lui a1, %hi(TASK_DESC_VSHCI_FLASH)\n"
    "    addi sp, sp, -16\n"
    "    addi a1, a1, %lo(TASK_DESC_VSHCI_FLASH)\n"
    "    li a0, 3\n"
    "    sw ra, 12(sp)\n"
    "    call r_ke_task_create\n"
    "    lw ra, 12(sp)\n"
    "    addi sp, sp, 16\n"
    "1:\n"
    "    tail r_register_esp_vendor_cmd_handler_hack\n"
    ".size r_vshci_init, .-r_vshci_init\n"
    ".popsection\n"
);
