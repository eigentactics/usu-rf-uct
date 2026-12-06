/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_ke_msg_dest_id_get(void *param)
{
    const uint16_t *dest_id =
        (const uint16_t *)((uintptr_t)param - 6u);
    return *dest_id;
}
