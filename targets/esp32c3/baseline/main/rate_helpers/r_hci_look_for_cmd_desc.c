/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "btdm/variant.h"

#if BTDM_FLASH_VARIANT
/* The flash build searches its own root table (hci_msg.o, same layout and
   OGF order 1, 3, 4, 5, 8, 0x3f), not the ROM's hci_cmd_desc_root_tab. */
extern uint8_t hci_cmd_desc_root_tab[] __asm__("hci_cmd_desc_root_tab_flash");
#else
extern uint8_t hci_cmd_desc_root_tab[];
#endif
extern uint8_t esp_vendor_cmd[];

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static uint32_t find_cmd_desc(uint32_t address, uint16_t count, uint32_t ocf)
{
    for (uint32_t i = 0; i < count; ++i, address += 12u) {
        const uint8_t *desc = (const uint8_t *)(uintptr_t)address;
        if ((load_le16(desc) & 0x3ffu) == ocf)
            return address;
    }
    return 0;
}

uint32_t r_hci_look_for_cmd_desc(uint32_t opcode)
{
    const uint32_t ogf = opcode >> 10;
    const uint32_t ocf = opcode & 0x3ffu;

    for (uint32_t i = 0; i < 6u; ++i) {
        const uint8_t *root = hci_cmd_desc_root_tab + 8u * i;
        if (root[0] == ogf) {
            const uint32_t address = load_le32(root + 4);
            const uint16_t count = load_le16(root + 2);
            if (address != 0) {
                const uint32_t match = find_cmd_desc(address, count, ocf);
                if (match != 0)
                    return match;
            }
            break;
        }
    }

    if (opcode <= 0xfc80u)
        return 0;

    const uint32_t address = load_le32(esp_vendor_cmd);
    if (address == 0)
        return 0;

    return find_cmd_desc(address, load_le16(esp_vendor_cmd + 4), ocf);
}
