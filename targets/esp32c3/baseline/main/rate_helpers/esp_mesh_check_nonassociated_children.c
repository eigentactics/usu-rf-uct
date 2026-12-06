/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_lookup_result {
    int8_t child;
    uint8_t reserved;
    int16_t index;
};

_Static_assert(offsetof(struct mesh_lookup_result, index) == 2,
               "Unexpected route lookup result layout");

extern uint8_t mesh_route_table[80];
extern void esp_mesh_lookup_route(void *, uint8_t *, struct mesh_lookup_result *);
extern void mesh_update_route_table(int, int, int);

/* Use the external memset symbol without allowing builtin expansion. */
extern void *mesh_external_memset(void *, int, size_t) __asm__("memset");

uint32_t esp_mesh_check_nonassociated_children(void *addr, void *unused_ptr,
                                               uint32_t unused_2, uint32_t unused_3)
{
    uint8_t lookup_arg = UINT8_MAX;
    struct mesh_lookup_result result;

    (void)unused_ptr;
    (void)unused_2;
    (void)unused_3;

    esp_mesh_lookup_route(addr, &lookup_arg, &result);

    if (result.index != -1) {
        int child = result.child;
        const uint8_t *entry = mesh_route_table + (40 + 4 * child);
        uintptr_t base = (uintptr_t)entry[0]
                       | ((uintptr_t)entry[1] << 8)
                       | ((uintptr_t)entry[2] << 16)
                       | ((uintptr_t)entry[3] << 24);

        mesh_external_memset((void *)(base + (uintptr_t)(6 * result.index)),
                             0, 6);
        mesh_update_route_table(child, 2, 1);
    }

    return 0;
}
