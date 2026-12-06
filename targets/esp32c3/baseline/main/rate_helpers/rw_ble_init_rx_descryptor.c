/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_ble_init_rx_descryptor(uint32_t a0, uint32_t a1, uint32_t a2,
                                  uint32_t a3, uint32_t a4, uint32_t a5)
{
    volatile uint32_t *const desc = (volatile uint32_t *)(uintptr_t)a0;

    desc[0] = 0;
    desc[1] = 0;
    desc[2] = 0;

    desc[0] = (desc[0] & UINT32_C(0xffff8000)) | (a1 & UINT32_C(0x7fff));
    desc[4] = (desc[4] & UINT32_C(0xffff)) | (a2 << 16);
    desc[3] = (desc[3] & UINT32_C(0xffff)) | (a3 << 16);
    desc[1] = (desc[1] & ~UINT32_C(0xc0))
            | ((a4 & UINT32_C(1)) << 6)
            | ((a5 & UINT32_C(1)) << 7);

    return a0;
}
