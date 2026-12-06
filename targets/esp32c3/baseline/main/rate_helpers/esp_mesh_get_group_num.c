/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_group_addr[8];

typedef uint32_t mesh_group_word_t __attribute__((__may_alias__));

uint32_t esp_mesh_get_group_num(void)
{
    return *(const mesh_group_word_t *)(const void *)s_mesh_group_addr;
}
