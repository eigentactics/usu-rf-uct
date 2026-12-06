/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_mesh_conflict_roots;
extern void mesh_free(void *ptr, const char *func, int line);
extern uint32_t esp_mesh_quick_funcs_deinit(void);

uint32_t mesh_deinit_cb(void)
{
    uint32_t roots = s_mesh_conflict_roots;

    if (roots != 0) {
        mesh_free((void *)(uintptr_t)roots, "mesh_deinit_cb", 279);
        s_mesh_conflict_roots = 0;
    }

    return esp_mesh_quick_funcs_deinit();
}
