/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t sc_pkg_save(uint8_t *dst, uint32_t arg1, uint32_t arg2,
                     uint32_t arg3, uint32_t arg4)
{
    uint16_t value = (uint16_t)arg4;

    (void)arg1;
    (void)arg2;
    (void)arg3;

    memcpy(dst, &value, sizeof value);
    return 0;
}
