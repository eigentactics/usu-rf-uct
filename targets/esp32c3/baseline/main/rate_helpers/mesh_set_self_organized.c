/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_self_organized;
extern uint32_t g_mesh_stop_reconnection;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_disconnecting;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int32_t esp_wifi_disconnect(void);
extern void esp_mesh_clear_parent(const char *caller, int line);
extern bool esp_mesh_is_nwk_inited(void);
extern const char *reconnect_type2str(uint32_t type);

struct mesh_nwk_queue_item {
    uint32_t type;
    uint8_t payload[180];
};

extern int32_t esp_mesh_push_to_nwk_queue(struct mesh_nwk_queue_item *item,
                                          uint32_t wait);

/* Keep the external call rather than letting the compiler inline the clear. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

uint32_t mesh_set_self_organized(uint32_t enable, uint32_t search_parent,
                                 uint32_t reconnect_type)
{
    static const char caller[] = "mesh_set_self_organized";
    static const char tag[] = "mesh";
    volatile unsigned char *const organized =
        (volatile unsigned char *)&g_mesh_self_organized;
    volatile uint32_t *const stop_reconnection = &g_mesh_stop_reconnection;

    *organized = (unsigned char)enable;
    unsigned char enabled = *organized;
    *stop_reconnection = reconnect_type;

    if (enabled != 0) {
        if (search_parent != 0) {
            int32_t err = esp_wifi_disconnect();
            esp_mesh_clear_parent(caller, 319);
            if (err == 0) {
                g_is_wifi_disconnecting = 1;
            } else if (esp_mesh_is_nwk_inited()) {
                struct mesh_nwk_queue_item item;
                mesh_memset(item.payload, 0, sizeof item.payload);
                item.type = 6;
                esp_mesh_push_to_nwk_queue(&item, 0);
            }
        }
    } else if (reconnect_type == 2 && g_is_wifi_connected == 0) {
        *stop_reconnection = 1;
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != NULL) {
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                const char *mode = *organized != 0
                    ? "enable self-organizing" : "disable self-organizing";
                const char *search = search_parent != 0 ? ", search parent" : "";
                const char *type = reconnect_type2str(*stop_reconnection);
                log(3, tag, "I (%d) %s: [IO]%s%s<%s>\n",
                    (int32_t)timestamp, tag, mode, search, type);
            }
        }
    }

    return 0;
}
