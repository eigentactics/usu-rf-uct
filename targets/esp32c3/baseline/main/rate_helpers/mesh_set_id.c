/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ie[58];
extern uint8_t s_mesh_ie_crypto_plain_key[65];

extern uint32_t esp_wifi_vnd_mesh_get(uint8_t *, uint32_t);
extern uint32_t esp_wifi_vnd_mesh_set(const uint8_t *, uint32_t);
extern void mesh_encrypt_ie_plain_key(uint8_t *, const uint8_t *);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

uint32_t mesh_set_id(uint32_t id)
{
    if (id == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log_write = (mesh_log_fn)osi[83];
                if (log_write != NULL) {
                    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                    uint32_t now = timestamp();
                    log_write(3u, mesh_log_strings, mesh_log_strings + 0x30,
                              (int)now, mesh_log_strings,
                              mesh_log_strings + 0x28, 1698u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    _Alignas(4) uint8_t current_ie[58];
    const uint8_t *mesh_id = (const uint8_t *)(uintptr_t)id;

    /* Keep the library calls even when the compiler can inline fixed sizes. */
    void *(*volatile fill)(void *, int, size_t) = memset;
    fill(current_ie, 0, sizeof current_ie);
    if (esp_wifi_vnd_mesh_get(current_ie, 0) != 0)
        return 1;

    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(g_mesh_ext_cfg + 6, mesh_id, 6);
    mesh_encrypt_ie_plain_key(s_mesh_ie_crypto_plain_key, mesh_id);
    copy(g_mesh_ie + 8, mesh_id, 6);
    return esp_wifi_vnd_mesh_set(g_mesh_ie, 0);
}
