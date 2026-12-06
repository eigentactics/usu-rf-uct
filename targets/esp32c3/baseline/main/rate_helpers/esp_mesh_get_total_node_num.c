/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern int32_t esp_wifi_vnd_mesh_get(void *, uint32_t);

/* Preserve the external memset call rather than expanding it as a builtin. */
extern void *mesh_node_num_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t mesh_halfword __attribute__((__may_alias__));

uint32_t esp_mesh_get_total_node_num(void)
{
    _Alignas(4) uint8_t ie[58];
    volatile mesh_halfword *const total =
        (volatile mesh_halfword *)(g_mesh_ie + 20);

    mesh_node_num_memset(ie, 0, sizeof ie);
    esp_wifi_vnd_mesh_get(ie, 0);

    const uint16_t fetched = *(const mesh_halfword *)(ie + 20);
    if (*total != fetched)
        *total = fetched;

    return *total;
}
