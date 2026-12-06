/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_handler[];
extern uint8_t hci_command_handler_tab_esp_hack[];

uint32_t r_register_esp_vendor_cmd_handler_hack(void)
{
    register uint32_t result __asm__("a0");

    /* The original leaves the incoming value in a0 unchanged. */
    __asm__ volatile (
        "lui a5, %%hi(esp_handler)\n\t"
        "lui a4, %%hi(hci_command_handler_tab_esp_hack)\n\t"
        "addi a5, a5, %%lo(esp_handler)\n\t"
        "addi a4, a4, %%lo(hci_command_handler_tab_esp_hack)\n\t"
        "sw a4, 0(a5)\n\t"
        "li a4, 7\n\t"
        "sh a4, 4(a5)\n\t"
        "mv %0, a0"
        : "=r" (result)
        :
        : "a4", "a5", "memory"
    );

    return result;
}
