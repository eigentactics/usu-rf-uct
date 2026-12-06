/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_inited;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t s_mesh_ie_crypto_plain_key[65];

extern size_t strnlen(const char *, size_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

/* The binary reads a0 and a1 as arguments despite the supplied void prototype. */
uint32_t mesh_get_ie_crypto_key_impl(void *out, uint32_t capacity)
    __asm__("esp_mesh_get_ie_crypto_key");

uint32_t mesh_get_ie_crypto_key_impl(void *out, uint32_t capacity)
{
    if (!g_is_mesh_inited) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                log(3u, mesh_tag, "I (%d) %s: mesh is not inited\n",
                    (int)timestamp, mesh_tag);
            }
        }
        return UINT32_C(0x4002);
    }

    if (out == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                log(3u, mesh_tag, "I (%d) %s: %s %u null args\n",
                    (int)timestamp, mesh_tag, "mesh.c", 0xb24u);
            }
        }
        return UINT32_C(0x4008);
    }

    if (capacity < 8u || capacity > 64u)
        return UINT32_C(0x4008);

    size_t count = strnlen((const char *)s_mesh_ie_crypto_plain_key, 64u);
    if (count > capacity)
        count = capacity;

    memcpy(out, s_mesh_ie_crypto_plain_key, count);
    return 0;
}
