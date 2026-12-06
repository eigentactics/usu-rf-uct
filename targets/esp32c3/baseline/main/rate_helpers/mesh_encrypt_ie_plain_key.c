/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void *wpa_crypto_funcs[];
extern uint8_t s_mesh_ext_crypto_config[36];

extern size_t strnlen(const char *, size_t);
extern uint32_t esp_mesh_set_ie_crypto_key_internal(const void *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(uint32_t);
typedef int (*mesh_pbkdf2_fn)(const char *, const uint8_t *, size_t, int,
                             uint8_t *, size_t);

uint32_t mesh_encrypt_ie_plain_key(void *key, void *address,
                                   uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (key == NULL || address == NULL) {
        const uint32_t error = 0x4008u;

        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83]; /* offset 332 */
                if (log != NULL) {
                    static const char tag[] = "mesh";
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85]; /* offset 340 */
                    uint32_t time = timestamp(error);

                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        (int)time, tag, "mesh.c",
                        key == NULL ? 1498u : 1499u);
                }
            }
        }
        return error;
    }

    const uint8_t *bytes = address;
    char salt[18] = {0};

    (void)snprintf(salt, sizeof salt, "%02x:%02x:%02x:%02x:%02x:%02x",
                   (unsigned)bytes[0], (unsigned)bytes[1],
                   (unsigned)bytes[2], (unsigned)bytes[3],
                   (unsigned)bytes[4], (unsigned)bytes[5]);

    mesh_pbkdf2_fn derive = (mesh_pbkdf2_fn)wpa_crypto_funcs[3];
    if (derive != NULL) {
        size_t salt_len = strnlen(salt, sizeof salt);
        (void)derive(key, (const uint8_t *)salt, salt_len, 4096,
                     s_mesh_ext_crypto_config, 32u);
    }

    return esp_mesh_set_ie_crypto_key_internal(s_mesh_ext_crypto_config, 32u);
}
