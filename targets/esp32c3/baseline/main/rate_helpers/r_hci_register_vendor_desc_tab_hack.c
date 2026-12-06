/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_vendor_cmd[];
extern uint8_t hci_cmd_desc_tab_vs_esp_hack[84];

uint32_t r_hci_register_vendor_desc_tab_hack(void)
{
    uint32_t result;

    /* The original leaves the incoming value of a0 unchanged. */
    __asm__ volatile (
        "lui a5, %%hi(esp_vendor_cmd)\n\t"
        "lui a4, %%hi(hci_cmd_desc_tab_vs_esp_hack)\n\t"
        "addi a5, a5, %%lo(esp_vendor_cmd)\n\t"
        "addi a4, a4, %%lo(hci_cmd_desc_tab_vs_esp_hack)\n\t"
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
