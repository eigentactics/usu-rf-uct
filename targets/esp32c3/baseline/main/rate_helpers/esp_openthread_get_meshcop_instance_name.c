/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_meshcop_instance_name[];

uint32_t esp_openthread_get_meshcop_instance_name(void)
{
    return (uint32_t)s_meshcop_instance_name[0]
         | ((uint32_t)s_meshcop_instance_name[1] << 8)
         | ((uint32_t)s_meshcop_instance_name[2] << 16)
         | ((uint32_t)s_meshcop_instance_name[3] << 24);
}
