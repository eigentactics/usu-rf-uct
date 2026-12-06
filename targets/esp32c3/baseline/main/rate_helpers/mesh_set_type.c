/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_root_fixed;
extern uint8_t g_is_standalone_sta;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_disconnecting;
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_manual_nwk[8];
extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_ext_cfg[208];
extern void **g_osi_funcs_p;

extern uint32_t esp_wifi_get_mode(uint32_t *mode);
extern uint32_t esp_wifi_set_mode(uint32_t mode);
extern uint32_t esp_wifi_disconnect(void);
extern const char *mesh_ie_type2str(uint8_t type);
extern void mesh_set_self_organized(uint32_t enable, uint32_t select_parent,
                                    uint32_t reset);
extern void esp_mesh_nvs_set_layer(uint32_t layer);
extern void esp_mesh_nvs_set_assoc(uint32_t assoc);
extern uint32_t esp_mesh_is_nwk_inited(void);
extern void esp_mesh_recv_release(uint32_t queue);
extern uint32_t mesh_nwk_manual_networking(void *network);
extern uint32_t mesh_connect_to_router(uint32_t reason);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint16_t mesh_half_t __attribute__((__may_alias__));

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static void mesh_set_type_log(uint32_t type, uint32_t error,
                              const char *format)
{
    static const char tag[] = "mesh";

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (!osi)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    if (!log)
        return;

    int timestamp = (int)((mesh_timestamp_fn)osi[85])();
    const char *name = mesh_ie_type2str((uint8_t)type);
    log(3, tag, format, timestamp, tag, name, error);
}

uint32_t mesh_set_type(uint32_t type)
{
    unsigned char *const root = (unsigned char *)&g_mesh_is_root;
    volatile mesh_word_t *const manual_word =
        (volatile mesh_word_t *)(void *)g_mesh_manual_nwk;
    volatile mesh_half_t *const manual_half =
        (volatile mesh_half_t *)(void *)(g_mesh_manual_nwk + 4);

    uint32_t error;

    if (type <= 1) {
        uint32_t mode;
        if (esp_wifi_get_mode(&mode) != 0 || mode != 3) {
            error = esp_wifi_set_mode(3);
            if (error != 0) {
                mesh_set_type_log(type, error,
                    "I (%d) %s: [CONFIG]fail to set %s(AP+STA mode), err:0x%x\n");
                goto fail;
            }
        }
    } else if (type == 3 || type == 4) {
        error = esp_wifi_set_mode(1);
        if (error != 0) {
            mesh_set_type_log(type, error,
                "I (%d) %s: [CONFIG]fail to set %s(station mode), err:0x%x\n");
            goto fail;
        }
    } else {
        error = 0x4008;
        goto fail;
    }

    if (type == 1 || type == 4) {
        *root = 1;
        g_is_root_fixed = 1;
        g_is_standalone_sta = (type == 4);
        *manual_word = 1;
        *manual_half = 1;
        mesh_set_self_organized(0, 0, 0);
    } else {
        if (type == 0) {
            g_is_standalone_sta = 0;
            *root = 0;
            g_is_root_fixed = 0;
            g_mesh_ie[7] = 0;
        } else {
            *root = 0;
            g_is_root_fixed = 0;
            g_is_standalone_sta = 1;
        }
        *manual_word = 0;
        *(volatile mesh_word_t *)(void *)(g_mesh_manual_nwk + 4) = 0;
        mesh_set_self_organized(1, 1, 0);
    }

    esp_mesh_nvs_set_layer(0);
    esp_mesh_nvs_set_assoc(0);

    if (g_is_wifi_connected && esp_wifi_disconnect() == 0)
        g_is_wifi_disconnecting = 1;

    if (!esp_mesh_is_nwk_inited())
        return 0;

    if (type == 0 || type == 3) {
        esp_mesh_recv_release(1);
        return 0;
    } else if (type == 1 || type == 4) {
        /* Retail: type 1 (MESH_NODE) shares the type 4 path; 2 and > 4 return 0x4008. */
        if (*root && (g_mesh_ext_cfg[196] & 2)) {
            struct {
                uint32_t word;
                uint16_t half;
                uint16_t reserved;
            } network;

            network.word = *manual_word;
            network.half = *manual_half;
            network.reserved = 0;
            return mesh_nwk_manual_networking(&network);
        }
        return mesh_connect_to_router(39);
    }

    return 0x4008;

fail:
    mesh_set_type_log(type, error,
        "I (%d) %s: [CONFIG]fail to set %s, err:0x%x\n");
    return error;
}
