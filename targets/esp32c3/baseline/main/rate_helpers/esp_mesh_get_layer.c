/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_is_root;
extern uint8_t g_is_wifi_connected;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;

typedef uint16_t mesh_halfword_t __attribute__((__may_alias__));

uint32_t esp_mesh_get_layer(void)
{
    if (!*(const volatile uint8_t *)&g_is_mesh_inited ||
        !*(const volatile uint8_t *)&g_is_mesh_started)
        return UINT32_MAX;

    if (*(const volatile unsigned char *)&g_mesh_is_root)
        return 1;

    if (!*(const volatile uint8_t *)&g_is_wifi_connected)
        return UINT32_MAX;

    if (*(const volatile uint32_t *)&g_mesh_topology == 0)
        return *(const volatile uint8_t *)&g_mesh_ie[15];

    /* Load bytes 2–3 of the pointer object itself, not of its pointee. */
    return *(const volatile mesh_halfword_t *)
        ((const unsigned char *)&g_mesh_chain + 2);
}
