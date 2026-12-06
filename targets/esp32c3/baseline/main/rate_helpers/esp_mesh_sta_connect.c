/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_is_parent_set;
extern uint8_t g_is_wifi_connecting;
extern uint8_t g_is_wifi_disconnecting;
extern uint32_t g_mesh_stop_reconnection;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern void esp_mesh_send_event_internal(uint32_t, const void *, uint32_t);
extern void mesh_csa_set_bssid(uint32_t, uint32_t);
extern int32_t esp_wifi_scan_stop(void);
extern int32_t esp_wifi_connect(void);

/* Keep the external memset call rather than using the compiler builtin. */
extern void *mesh_connect_memset(void *, int, size_t) __asm__("memset");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

static uint8_t mesh_root_byte(void)
{
    /* The original loads the low byte, not the full 32-bit symbol. */
    return *(const volatile unsigned char *)&g_mesh_is_root;
}

static mesh_log_fn mesh_get_logger(void **osi)
{
    return osi ? (mesh_log_fn)osi[332 / 4] : (mesh_log_fn)0;
}

static uint32_t mesh_log_timestamp(void **osi)
{
    return ((mesh_timestamp_fn)osi[340 / 4])();
}

uint32_t esp_mesh_sta_connect(uint32_t source, uint32_t line)
{
    if (mesh_root_byte() && (g_mesh_ext_cfg[196] & 2u))
        return 0;

    if (!s_is_parent_set) {
        struct {
            uint32_t type;
            uint8_t payload[180];
        } message;

        mesh_connect_memset(message.payload, 0, sizeof message.payload);
        message.type = 6;
        esp_mesh_push_to_nwk_queue(&message, 0);
        return 0;
    }

    if (mesh_root_byte())
        mesh_csa_set_bssid(source, line);

    if (g_is_wifi_connecting || g_is_wifi_disconnecting ||
        g_mesh_stop_reconnection == 1u) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            mesh_log_fn log = mesh_get_logger(osi);

            if (log) {
                uint32_t now = mesh_log_timestamp(osi);
                const char *parent = s_is_parent_set ? "set" : "not set";
                int connecting = g_is_wifi_connecting;
                int disconnecting = g_is_wifi_disconnecting;
                uint32_t stop = g_mesh_stop_reconnection;
                const char *action =
                    (connecting || disconnecting || stop == 1u)
                    ? "stop reconnect" : "reconnect";

                log(3, mesh_tag,
                    "I (%d) %s: <%s,%d>parent is %s<%s>"
                    "g_is_wifi_connecting:%d, g_is_wifi_disconnecting:%d, "
                    "g_mesh_stop_reconnection:%d\n",
                    (int32_t)now, mesh_tag, (const char *)(uintptr_t)source,
                    (int32_t)line, parent, action, connecting, disconnecting,
                    (int32_t)stop);
            }
        }

        if (g_mesh_stop_reconnection != 0u)
            esp_mesh_send_event_internal(21, NULL, 0);
        return 0;
    }

    if (esp_wifi_scan_stop() == 0 && g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = mesh_get_logger(osi);

        if (log) {
            uint32_t now = mesh_log_timestamp(osi);
            log(3, mesh_tag,
                "I (%d) %s: %d[wifi]scan in progress, stop scan, from %d\n",
                (int32_t)now, mesh_tag, 0xbdf, (int32_t)line);
        }
    }

    if (esp_wifi_connect() == 0x3011) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            mesh_log_fn log = mesh_get_logger(osi);

            if (log) {
                uint32_t now = mesh_log_timestamp(osi);
                log(3, mesh_tag,
                    "I (%d) %s: %d[wifi]unexpected, scan in progress, "
                    "stop connect, from %d\n",
                    (int32_t)now, mesh_tag, 0xbe3, (int32_t)line);
            }
        }

        /* Reload the table after the optional info log. */
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = mesh_get_logger(osi);

        if (log) {
            uint32_t now = mesh_log_timestamp(osi);
            log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                (int32_t)now, mesh_tag, "mesh_parent.c", 0xbe5);
        }
    }

    g_is_wifi_connecting = 1;
    return 0;
}
