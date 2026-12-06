/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_init_rx_descryptor(uint32_t address, uint32_t arg1,
                                    uint32_t arg2, uint32_t arg3)
{
    volatile uint32_t *const words = (volatile uint32_t *)(uintptr_t)address;

    words[0] = 0;
    words[2] = 0;
    words[3] = 0;

    words[0] = (words[0] & UINT32_C(0xffff8000)) |
               (arg1 & UINT32_C(0x00007fff));
    words[2] = (words[2] & UINT32_C(0x0000ffff)) | (arg2 << 16);
    words[3] = (words[3] & UINT32_C(0xffff0000)) |
               (arg3 & UINT32_C(0x0000ffff));

    return address;
}
