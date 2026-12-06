/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_nvs_handle;
extern void **g_osi_funcs_p;

uint32_t esp_mesh_nvs_deinit(void)
{
    uint32_t (*close_nvs)(uint32_t) =
        (uint32_t (*)(uint32_t))g_osi_funcs_p[74];
    uint32_t result = close_nvs((uint32_t)(uintptr_t)mesh_nvs_handle);

    mesh_nvs_handle = (void *)(uintptr_t)UINT32_MAX;
    return result;
}
