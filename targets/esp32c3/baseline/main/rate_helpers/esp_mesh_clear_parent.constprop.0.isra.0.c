/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_is_parent_set;

uint32_t esp_mesh_clear_parent(void)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");

__attribute__((naked))
uint32_t esp_mesh_clear_parent(void)
{
    /* The zero branch returns with the incoming a0 unchanged. */
    __asm__(
        "lui a5, %hi(s_is_parent_set)\n\t"
        "lbu a5, %lo(s_is_parent_set)(a5)\n\t"
        "beqz a5, 1f\n\t"
        "tail esp_mesh_clear_parent.part.0\n"
        "1:\n\t"
        "ret\n\t"
    );
}
