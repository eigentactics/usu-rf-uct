/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t s_mesh_last_layer;

extern uint32_t change_layer_abi(void *, void *, void *, void *)
    __asm__("mesh_nwk_change_layer");
extern void clear_parent_abi(uint32_t)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");

uint32_t mesh_node_process_disconnect(void *arg0, void *arg1,
                                      void *arg2, void *arg3)
{
    /* Preserve the argument registers passed through at the first call. */
    uint32_t layer = change_layer_abi(arg0, arg1, arg2, arg3);

    s_mesh_last_layer = (uint16_t)layer;
    /* The halfword store leaves the full return value in a0. */
    clear_parent_abi(layer);

    *(uint32_t *)arg2 = 6;
    return 0;
}
