/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int mesh_ap_compare(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *mesh_ap_copy(void *, const void *, size_t)
    __asm__("memcpy");

static void *mesh_ap_load_pointer(const unsigned char *p)
{
    uint32_t address = (uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24);
    return (void *)(uintptr_t)address;
}

uint32_t esp_mesh_ap_list_find(void *list, uint32_t key_address,
                               uint32_t update)
{
    if (key_address == 0 || list == NULL)
        return 0;

    const unsigned char *key = (const unsigned char *)(uintptr_t)key_address;
    unsigned char *entry = mesh_ap_load_pointer(list);

    while (entry != NULL) {
        if (mesh_ap_compare(entry, key, 6) == 0) {
            if (update == 0)
                return 1;

            int old_value = (int8_t)entry[44];
            int new_value = (int8_t)key[44];
            if (old_value >= -1 || new_value < old_value)
                entry[44] = (unsigned char)new_value;

            void *dst = mesh_ap_load_pointer(entry + 92);
            if (dst != NULL) {
                const void *src = mesh_ap_load_pointer(key + 92);
                if (src != NULL)
                    mesh_ap_copy(dst, src, 58);
            }

            dst = mesh_ap_load_pointer(entry + 96);
            if (dst != NULL) {
                const void *src = mesh_ap_load_pointer(key + 96);
                if (src != NULL) {
                    mesh_ap_copy(dst, src, 13);
                    return update;
                }
            }

            return 1;
        }

        entry = mesh_ap_load_pointer(entry + 112);
    }

    return 0;
}
