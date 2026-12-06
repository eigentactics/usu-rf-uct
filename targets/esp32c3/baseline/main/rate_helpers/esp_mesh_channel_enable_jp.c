/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef enum {
    WIFI_COUNTRY_POLICY_AUTO = 0,
    WIFI_COUNTRY_POLICY_MANUAL = 1
} wifi_country_policy_t;

typedef struct {
    char cc[3];
    uint8_t schan;
    uint8_t nchan;
    int8_t max_tx_power;
    wifi_country_policy_t policy;
} wifi_country_t;

extern int32_t esp_wifi_set_country(const wifi_country_t *country);
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

uint32_t esp_mesh_channel_enable_jp(void)
{
    _Alignas(4) static const uint8_t jp_country[12] = {
        0x4a, 0x50, 0x00, 0x01, 0x0e, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00
    };
    static const char tag[] = "mesh";
    static const char format[] =
        "I (%d) %s: [CONFIG]fail to set country for channel 14, err:0x%x\n";
    wifi_country_t country;

    /* Preserve the external memcpy call even with builtin optimization. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(&country, jp_country, sizeof jp_country);

    uint32_t result = (uint32_t)esp_wifi_set_country(&country);
    if (result != 0 && g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log_write = (mesh_log_fn)osi[83];
            if (log_write != NULL) {
                mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                log_write(3u, tag, format, (int)now, tag, (unsigned)result);
            }
        }
    }

    return result;
}
