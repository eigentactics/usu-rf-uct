/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_current_parent[92];
extern uint8_t s_parent_cyclic_list[8];
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t size, const char *caller, unsigned line);
extern void mesh_free(void *ptr, const char *caller, unsigned line);
extern int esp_mesh_get_parent_bssid(void *bssid);
extern void esp_mesh_ap_list_clear(void *list);
extern void esp_mesh_ap_enqueue(void *list, void *entry);
extern void esp_mesh_parent_reselect(uint32_t reason, uint32_t mode);

extern void *cycle_memset(void *, int, size_t) __asm__("memset");
extern void *cycle_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*osi_query_fn)(void);
typedef void (*osi_log_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_node_process_cycle(uint32_t reason)
{
    static const char caller[] = "mesh_node_process_cycle";
    static const char tag[] = "mesh";
    static const char file[] = "mesh_parent.c";
    static const char format[] =
        "E (%d) %s: [%s,%d] malloc mesh_map(size:%d)fail, heap:%d\n";

    uint8_t *entry = mesh_malloc(108, caller, 3172);

    if (entry != NULL) {
        cycle_memset(entry, 0, 108);
        esp_mesh_get_parent_bssid(entry);
        cycle_memcpy(entry + 6, g_mesh_current_parent + 6, 32);
        esp_mesh_ap_list_clear(s_parent_cyclic_list);
        esp_mesh_ap_enqueue(s_parent_cyclic_list, entry);
        mesh_free(entry, caller, 3179);
    } else {
        void **osi = g_osi_funcs_p;

        if (osi != NULL) {
            osi_log_fn log = (osi_log_fn)osi[83];

            if (log != NULL) {
                uint32_t timestamp = ((osi_query_fn)osi[85])();
                uint32_t heap = ((osi_query_fn)g_osi_funcs_p[46])();

                log(1, tag, format, (int32_t)timestamp, tag, file,
                    3181, 108, (int32_t)heap);
            }
        }
    }

    if (reason == 22)
        esp_mesh_parent_reselect(22, 2);

    return 0;
}
