/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * This must resolve to the original descriptor table so the returned pointers
 * retain their identity. If .LANCHOR2 is local to hci_msg.o, expose it to this
 * translation unit at link time.
 */
extern const unsigned char hci_evt_desc_table[] __asm__("w59_hci_msg_LANCHOR2");

const void *r_hci_look_for_evt_desc(uint8_t event_code)
{
    for (size_t i = 0; i < 9; ++i) {
        const unsigned char *desc = hci_evt_desc_table + i * 8;
        if (desc[0] == event_code)
            return desc;
    }

    return NULL;
}
