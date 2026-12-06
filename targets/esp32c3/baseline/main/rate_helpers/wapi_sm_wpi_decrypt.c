/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wapi_sm_wpi_crypt_part_0(uint8_t *, uint8_t *, uint8_t *,
                                    uint32_t, uint8_t *, int)
    __asm__("wapi_sm_wpi_crypt.part.0");

int wapi_sm_wpi_decrypt(uint8_t *arg0, uint8_t *arg1, uint8_t *arg2,
                       uint32_t arg3, uint8_t *arg4, uint8_t *arg5)
{
    (void)arg5;
    if (!arg2)
        return 1;

    return wapi_sm_wpi_crypt_part_0(arg0, arg1, arg2, arg3, arg4, 1);
}
