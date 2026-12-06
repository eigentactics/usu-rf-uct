/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Bind this reference to the original descriptor table. If .LANCHOR3
 * is local to hci_msg.o, the replacement build must make it link-visible.
 */
extern const unsigned char le_evt_desc_table[20 * 8]
    __asm__("w59_hci_msg_LANCHOR3");

const void *r_hci_look_for_le_evt_desc(uint32_t subevent_code)
{
    for (size_t i = 0; i < 20; ++i) {
        const unsigned char *entry = le_evt_desc_table + i * 8;
        if ((uint32_t)entry[0] == subevent_code)
            return entry;
    }

    return NULL;
}
