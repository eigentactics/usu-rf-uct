/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ie[58];
extern uint32_t g_mesh_topology;
extern void *g_mesh_chain;

extern uint32_t esp_mesh_is_root_conflicts_allowed(void);
extern int32_t esp_wifi_vnd_mesh_get(void *, void *);
extern uint32_t esp_mesh_is_same_router(void *);
extern int32_t esp_wifi_vnd_mesh_set(void *, void *);

static void *load_pointer(const unsigned char *src)
{
    void *value;
    unsigned char *dst = (unsigned char *)&value;

    for (size_t i = 0; i < sizeof value; ++i)
        dst[i] = src[i];

    return value;
}

uint32_t mesh_parent_check_root_conflict(void *list, void *unused1,
                                        uint32_t unused2, uint32_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (esp_mesh_is_root_conflicts_allowed() != 0)
        return 0;
    if ((g_mesh_ext_cfg[196] & 0x02u) != 0)
        return 0;

    _Alignas(4) unsigned char local_ie[58];
    memset(local_ie, 0, sizeof local_ie);

    const unsigned char *head = list;
    if (head == NULL || load_pointer(head) == NULL || head[4] == 0)
        return 0;
    if (esp_wifi_vnd_mesh_get(local_ie, NULL) != 0)
        return 0;
    if ((local_ie[30] & 0x20u) != 0)
        return 0;

    uint32_t root_count = 0;
    const unsigned char *node = load_pointer(head);

    do {
        const unsigned char *ie = load_pointer(node + 92);
        if (ie != NULL) {
            unsigned layer;
            if (g_mesh_topology == 0)
                layer = ie[15];
            else
                layer = (unsigned)node[102] | ((unsigned)node[103] << 8);

            if (layer == 1 && (ie[30] & 0x40u) == 0 &&
                esp_mesh_is_same_router(load_pointer(node + 96)) == 1) {
                if (++root_count != 1) {
                    g_mesh_ie[30] |= 0x20u;
                    (void)esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
                }
            }
        }
        node = load_pointer(node + 112);
    } while (node != NULL);

    return 0;
}
