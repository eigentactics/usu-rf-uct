/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint32_t mesh_free(void *ptr, const char *caller, unsigned line);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t wifi_vnd_ext_mesh_roots_free_part_0(uint32_t index)
    __asm__("_wifi_vnd_ext_mesh_roots_free.part.0");

uint32_t wifi_vnd_ext_mesh_roots_free_part_0(uint32_t index)
{
    uint8_t *entry = wifi_vnd_ext_mesh_roots + (index << 3);
    volatile alias_u16 *flags = (volatile alias_u16 *)(void *)entry;
    volatile alias_u32 *ptr_word = (volatile alias_u32 *)(void *)(entry + 4);

    uint32_t result = mesh_free((void *)(uintptr_t)*ptr_word,
                                "_wifi_vnd_ext_mesh_roots_free", 927);
    uint16_t old_flags = *flags;
    *ptr_word = 0;
    *flags = (uint16_t)(old_flags & 0x00feu);
    return result;
}
