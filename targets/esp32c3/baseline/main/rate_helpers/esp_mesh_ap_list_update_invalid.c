/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esp_mesh_ap_list_find_invalid(uint32_t, void *, void *, uint32_t);

static uint32_t load_le32(const void *address)
{
    const unsigned char *p = address;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_ap_list_update_invalid(void *list, void *invalid_list,
                                         uint32_t value)
{
    if (list == 0)
        return 0;

    unsigned char *node = (unsigned char *)(uintptr_t)load_le32(list);
    if (node == 0 || invalid_list == 0 || load_le32(invalid_list) == 0)
        return 0;

    do {
        if (load_le32(node + 92) != 0)
            esp_mesh_ap_list_find_invalid(1, invalid_list, node, value);

        node = (unsigned char *)(uintptr_t)load_le32(node + 112);
    } while (node != 0);

    return 0;
}
