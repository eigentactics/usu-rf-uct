/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "btdm/variant.h"

#if BTDM_FLASH_VARIANT
/* The flash member returns its own table (hci_msg.o .LANCHOR4). The global
   name is also assigned by esp32c3.rom.ld (0x3ff1ef50), where the firmware
   link would bind it, so use the member rewrite's export. */
extern uint8_t hci_evt_le_desc_tab_esp[8] __asm__("w59_hci_msg_LANCHOR4");
#else
extern uint8_t hci_evt_le_desc_tab_esp[8];
#endif

uint32_t r_hci_look_for_le_evt_desc_esp(uint32_t subevent_code)
{
    if (subevent_code != UINT32_C(0xf0))
        return 0;

    return (uint32_t)(uintptr_t)hci_evt_le_desc_tab_esp;
}
