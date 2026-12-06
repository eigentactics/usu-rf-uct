/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_ext_crypto_config[36];
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint8_t g_mesh_ext_cfg[208];
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;

extern void esp_mesh_set_ie_crypto_funcs_internal(const void *);
extern void esp_mesh_set_ie_crypto_key_internal(const uint8_t *, uint32_t);
extern uint32_t is_my_ie_encrypted(void);
extern void mesh_init_cb(void);
extern void mesh_tx_cb(void);
extern void esp_wifi_vnd_mesh_init(void (*)(void), void (*)(void), uint32_t);
extern void esp_wifi_vnd_mesh_get(uint8_t *, void **);
extern uint32_t esp_wifi_vnd_mesh_set(uint8_t *, void **);

/* Keep these as external calls even when compiler builtins are enabled. */
extern void *mesh_ie_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_ie_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_mesh_ie_init(void)
{
    const uint8_t *p = s_mesh_ext_crypto_config + 32;
    uintptr_t crypto_funcs = (uintptr_t)p[0]
                           | ((uintptr_t)p[1] << 8)
                           | ((uintptr_t)p[2] << 16)
                           | ((uintptr_t)p[3] << 24);

    esp_mesh_set_ie_crypto_funcs_internal((const void *)crypto_funcs);
    esp_mesh_set_ie_crypto_key_internal(s_mesh_ext_crypto_config, 32);
    uint32_t encrypted = is_my_ie_encrypted();
    esp_wifi_vnd_mesh_init(mesh_init_cb, mesh_tx_cb, encrypted);

    mesh_ie_memset(g_mesh_ie, 0, sizeof g_mesh_ie);
    g_mesh_chain = NULL;
    esp_wifi_vnd_mesh_get(g_mesh_ie, &g_mesh_chain);

    g_mesh_ie[7] = 0;
    mesh_ie_memcpy(g_mesh_ie + 8, g_mesh_ext_cfg + 6, 6);

    uint32_t topology = g_mesh_topology;
    g_mesh_ie[14] = topology == 0 ? (uint8_t)g_mesh_max_layer : 0;
    g_mesh_ie[16] = g_mesh_ext_cfg[189];
    g_mesh_ie[28] = 0x88;
    g_mesh_ie[29] = 0x88;
    g_mesh_ie[37] = 0x88;
    g_mesh_ie[44] = 0x88;
    g_mesh_ie[45] = 0;
    g_mesh_ie[15] = 0;
    g_mesh_ie[17] = 0;
    g_mesh_ie[26] = 0;
    g_mesh_ie[27] = 0;
    g_mesh_ie[30] = 0;
    mesh_ie_memset(g_mesh_ie + 51, 0, 6);
    g_mesh_ie[57] = 0;

    uintptr_t chain = topology != 0 ? (uintptr_t)g_mesh_max_layer : 0;
    g_mesh_chain = (void *)chain;
    return esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
}
