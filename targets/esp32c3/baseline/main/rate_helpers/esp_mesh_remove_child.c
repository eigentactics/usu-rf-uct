/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_conn[712];

extern void esp_mesh_pack_rmv_announcement(int32_t child, uint32_t announce);
extern void esp_mesh_delete_sub_children(int32_t child, int32_t selector);
extern void esp_mesh_txupQ_pending_insert_child(uint8_t *entry);

typedef uint16_t mesh_alias_u16 __attribute__((__may_alias__));

uint32_t esp_mesh_remove_child(uint32_t index, uint32_t announce)
{
    if (index >= g_mesh_ext_cfg[189])
        return UINT32_MAX;

    uint8_t *entry = g_mesh_conn + (index << 6);
    if ((*(const volatile mesh_alias_u16 *)(entry + 6) & 1u) == 0)
        return UINT32_MAX;

    int32_t child = (int32_t)index;
    if (child >= 128)
        child -= 256;

    if (announce != 0)
        esp_mesh_pack_rmv_announcement(child, announce);

    esp_mesh_delete_sub_children(child, -1);

    if (entry[16] != 0)
        esp_mesh_txupQ_pending_insert_child(entry);

    volatile uint8_t *flags = entry + 6;
    *flags = (uint8_t)(*flags & 0xfeu);
    return 0;
}
