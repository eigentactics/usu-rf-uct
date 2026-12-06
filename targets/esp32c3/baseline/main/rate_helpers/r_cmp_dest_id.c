/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_cmp_dest_id(void *ptr, uint32_t id)
{
    const unsigned char *bytes = ptr;
    uint32_t dest_id = (uint32_t)bytes[6] | ((uint32_t)bytes[7] << 8);
    return dest_id == id;
}
