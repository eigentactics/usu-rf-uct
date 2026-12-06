/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wapi_sm_wpi_crypt_part_0(uint8_t *, uint8_t *, uint8_t *,
                                   uint32_t, uint8_t *, uint8_t *)
    __asm__("wapi_sm_wpi_crypt.part.0");

int wapi_sm_wpi_encrypt(uint8_t *a0, uint8_t *a1, uint8_t *a2,
                        uint32_t a3, uint8_t *a4, uint8_t *a5)
{
    (void)a5;

    if (!a2)
        return 1;

    return wapi_sm_wpi_crypt_part_0(a0, a1, a2, a3, a4, (uint8_t *)0);
}
