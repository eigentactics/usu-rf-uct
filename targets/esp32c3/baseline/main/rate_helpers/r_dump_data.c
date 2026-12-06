/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_dump_data(uint32_t address, uint32_t value)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x1000d000u;
    volatile uint32_t *const config =
        (volatile uint32_t *)(uintptr_t)0x1000d004u;
    volatile uint32_t *const dump_address =
        (volatile uint32_t *)(uintptr_t)0x1000d00cu;

    *config = (*config & UINT32_C(0xffff0000)) | value;
    *control = *control | UINT32_C(4);
    *dump_address = address;
    *control = *control | UINT32_C(2);

    return address;
}
