/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*mesh_event_handler_t)(void *, const char *, int32_t, void *);
typedef uint32_t (*mesh_log_timestamp_t)(void);
typedef void (*mesh_log_write_t)(int, const char *, const char *, ...);

extern void *WIFI_EVENT;
extern void *WIFI_MESH_EVENT;
extern void **g_osi_funcs_p;

extern void mesh_wifi_event_cb(void *, const char *, int32_t, void *);
extern int32_t esp_event_handler_register(const char *, int32_t,
                                          mesh_event_handler_t, void *);
extern int32_t esp_event_handler_unregister(const char *, int32_t,
                                            mesh_event_handler_t);

uint32_t mesh_wifi_event_init(void)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh.c";
    const char *format;
    int line;

    int32_t status = esp_event_handler_register(WIFI_EVENT, -1,
                                                mesh_wifi_event_cb, NULL);
    if (status != 0) {
        format = "E (%d) %s: [%s,%d] failed to register wifi event(%x)\n";
        line = 214;
    } else {
        status = esp_event_handler_register(WIFI_MESH_EVENT, -1,
                                            mesh_wifi_event_cb, NULL);
        if (status == 0)
            return 0;

        (void)esp_event_handler_unregister(WIFI_EVENT, -1, mesh_wifi_event_cb);
        format = "E (%d) %s: [%s,%d] failed to register wifi mesh event(%x)\n";
        line = 221;
    }

    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        mesh_log_write_t log_write = (mesh_log_write_t)osi[83];
        if (log_write != NULL) {
            mesh_log_timestamp_t log_timestamp = (mesh_log_timestamp_t)osi[85];
            uint32_t timestamp = log_timestamp();
            log_write(1, tag, format, (int32_t)timestamp, tag, file, line,
                      (unsigned int)status);
        }
    }

    return UINT32_MAX;
}
