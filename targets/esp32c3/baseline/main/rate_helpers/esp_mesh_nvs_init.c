/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_nvs_handle;
extern void **g_osi_funcs_p;
extern void esp_mesh_nvs_operate(void *arg);

typedef int32_t (*mesh_nvs_open_fn)(const char *, unsigned int, uint32_t *);

uint32_t esp_mesh_nvs_init(void)
{
    if ((uintptr_t)mesh_nvs_handle == UINT32_MAX) {
        mesh_nvs_open_fn nvs_open = (mesh_nvs_open_fn)g_osi_funcs_p[73];

        (void)nvs_open("MESH", 1u, (uint32_t *)(void *)&mesh_nvs_handle);
        if ((uintptr_t)mesh_nvs_handle == UINT32_MAX)
            return UINT32_MAX;
    }

    uint32_t operation = 1;
    esp_mesh_nvs_operate(&operation);
    operation = 3;
    esp_mesh_nvs_operate(&operation);

    return 0;
}
