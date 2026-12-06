/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern int esp_wifi_get_config(int interface, void *config);
extern int is_my_ie_encrypted(void);
extern size_t strnlen(const char *s, size_t maxlen);

/* Keep the external memset call rather than allowing builtin expansion. */
extern void *mesh_config_memset(void *, int, size_t) __asm__("memset");

uint32_t esp_mesh_get_vnd_ssid_len(void)
{
    if ((esp_mesh_appie[0] | esp_mesh_appie[1] |
         esp_mesh_appie[2] | esp_mesh_appie[3]) == 0)
        return 0;

    _Alignas(8) char config[184];
    mesh_config_memset(config, 0, sizeof config);

    if (esp_wifi_get_config(1, config) != 0)
        return 0;

    uint32_t len = (uint32_t)strnlen(config, 32);
    if (len == 0)
        return 0;

    if (is_my_ie_encrypted())
        len = (len + 21u) & ~UINT32_C(15);
    else
        len += 6u;

    len += 7u;
    return len > 7u ? len : 0u;
}
