/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_current_parent[92];
extern void *g_mesh_chain;
extern void **g_osi_funcs_p;

extern void esp_mesh_map_deauth(const uint8_t *, unsigned);
extern void esp_mesh_nvs_set_assoc(unsigned);
extern void mesh_nwk_process_child_event(unsigned, unsigned);
extern int esp_wifi_vnd_mesh_get(void *, void *);
extern void esp_wifi_vnd_mesh_set(const void *, const void *);

/* Keep the original libc calls rather than expanding them as builtins. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint16_t mesh_alias_u16 __attribute__((__may_alias__));

static const char mesh_log_tag[] = "mesh";

uint32_t mesh_process_child_macconnected(void *event, void *layer_arg,
                                        uint32_t unused2, uint32_t unused3)
{
    const uint8_t *ev = event;
    const uint8_t *mac = ev + 8;
    _Alignas(4) uint8_t next_mac[6] = {0};
    _Alignas(4) uint8_t vendor_ie[58];
    uint16_t layer;

    (void)unused2;
    (void)unused3;

    mesh_memset(vendor_ie, 0, sizeof vendor_ie);

    if (g_mesh_topology == 0) {
        layer = g_mesh_ie[15];
    } else {
        /* The relocation addresses the symbol's storage, not its value. */
        layer = *(const mesh_alias_u16 *)
            ((const uint8_t *)&g_mesh_chain + 2);
    }

    if (layer >= g_mesh_max_layer) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t now = ((mesh_timestamp_fn)osi[85])();

                log(3, mesh_log_tag,
                    "I (%d) %s: [L:%d]ESP_REASON_MESH_LEAF deauth aid:%d, "
                    "%02x:%02x:%02x:%02x:%02x:%02x\n",
                    (int32_t)now, mesh_log_tag, (int32_t)(uintptr_t)layer_arg,
                    ev[14], (unsigned)mac[0], (unsigned)mac[1],
                    (unsigned)mac[2], (unsigned)mac[3],
                    (unsigned)mac[4], (unsigned)mac[5]);
            }
        }

        esp_mesh_map_deauth(mac, 102);
        if (g_mesh_ie[7] != 3) {
            g_mesh_ie[7] = 3;
            esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
        }
        esp_mesh_nvs_set_assoc(0);
    }

    mesh_memcpy(next_mac, mac, sizeof next_mac);
    next_mac[5] = (uint8_t)(next_mac[5] + 1);
    if (mesh_memcmp(next_mac, g_mesh_current_parent, sizeof next_mac) == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t now = ((mesh_timestamp_fn)osi[85])();

                log(3, mesh_log_tag,
                    "I (%d) %s: [CYCLIC]cyclic found, deauth aid:%d, "
                    "%02x:%02x:%02x:%02x:%02x:%02x\n",
                    (int32_t)now, mesh_log_tag, ev[14],
                    (unsigned)mac[0], (unsigned)mac[1],
                    (unsigned)mac[2], (unsigned)mac[3],
                    (unsigned)mac[4], (unsigned)mac[5]);
            }
        }
        esp_mesh_map_deauth(mac, 100);
    }

    mesh_nwk_process_child_event(15, 1);
    if (esp_wifi_vnd_mesh_get(vendor_ie, NULL) != 0) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t now = ((mesh_timestamp_fn)osi[85])();

            log(1, mesh_log_tag, "E (%d) %s: [%s,%d] get vnd ie fail!\n",
                (int32_t)now, mesh_log_tag, "mesh_parent.c", 3599);
        }
    } else if ((vendor_ie[30] & 1u) != 0 &&
               (g_mesh_ie[17] == g_mesh_ie[16] ||
                mesh_memcmp(mac, vendor_ie + 51, 6) == 0)) {
        g_mesh_ie[30] &= (uint8_t)~1u;
        mesh_memset(g_mesh_ie + 51, 0, 6);
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    return 0;
}
